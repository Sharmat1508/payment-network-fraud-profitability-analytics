"""Reproducible payment-risk case study. Run from any working directory."""
import argparse
import json
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, average_precision_score, precision_recall_curve

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ['trans_num','trans_date_trans_time','category','amt','lat','long','merch_lat','merch_long','is_fraud']
RATES = [0, .0025, .005, .01, .02, .05]
COST = {'review_cost': .50, 'legit_friction_cost': 1.0, 'prevention_fraction': .80}


def demo(n=200_000):
    """Invented data-generating process; no external data or identities."""
    r = np.random.default_rng(42)
    cat = r.choice(['grocery_pos','shopping_net','gas_transport','food_dining','entertainment','misc_net'], n, p=[.24,.19,.20,.15,.12,.10])
    t = pd.Timestamp('2025-01-01') + pd.to_timedelta(r.integers(0, 180*86400, n), unit='s')
    amount = np.round(np.clip(r.lognormal(3.8, 1.0, n), 1, 4000), 2)
    distance = r.exponential(16, n)
    lat = r.uniform(30, 45, n); lon = r.uniform(-115, -75, n)
    # Inject probabilistic relationships, not deterministic fraud labels.
    logits = -6.5 + 1.2*np.isin(cat,['shopping_net','misc_net']) + 1.0*(t.hour < 5) + 1.2*(amount > 160) + .9*(distance > 40) + .5*(amount > 400)
    y = r.binomial(1, 1/(1+np.exp(-logits)))
    return pd.DataFrame({'trans_num': ['D'+str(i) for i in range(n)],'trans_date_trans_time': t,'category':cat,'amt':amount,'lat':lat,'long':lon,'merch_lat':lat+distance/111,'merch_long':lon,'is_fraud':y})


def clean(raw):
    n = len(raw)
    d = raw[FIELDS].copy()
    d['trans_date_trans_time'] = pd.to_datetime(d['trans_date_trans_time'], errors='coerce')
    for c in ['amt','lat','long','merch_lat','merch_long','is_fraud']:
        d[c] = pd.to_numeric(d[c], errors='coerce')
    d = d.dropna(subset=FIELDS)
    valid = (d.amt > 0) & np.isfinite(d.amt) & d.is_fraud.isin([0,1]) & d.lat.between(-90,90) & d.merch_lat.between(-90,90) & d.long.between(-180,180) & d.merch_long.between(-180,180)
    d = d.loc[valid].copy()
    d['category'] = d.category.astype(str).str.strip().str.lower()
    d = d.loc[d.category.ne('')].sort_values('trans_date_trans_time').drop_duplicates('trans_num')
    d['is_fraud'] = d.is_fraud.astype(int)
    return d.reset_index(drop=True), {'input_rows':n,'clean_rows':len(d),'removed_rows':n-len(d)}


def features(d):
    a,b,c,e = [np.radians(d[k].to_numpy()) for k in ['lat','long','merch_lat','merch_long']]
    h = np.sin((c-a)/2)**2 + np.cos(a)*np.cos(c)*np.sin((e-b)/2)**2
    f = pd.DataFrame({'log_amount':np.log1p(d.amt), 'distance_km':6371*2*np.arcsin(np.sqrt(np.clip(h,0,1))), 'hour':d.trans_date_trans_time.dt.hour, 'weekday':d.trans_date_trans_time.dt.dayofweek})
    return pd.concat([f,pd.get_dummies(d.category,prefix='category',dtype=float)],axis=1)


def read_data(mode):
    if mode == 'demo':
        raw = demo().sort_values('trans_date_trans_time')
        cut = pd.Timestamp('2025-05-25')
        raw_train, raw_test = raw.loc[raw.trans_date_trans_time < cut],raw.loc[raw.trans_date_trans_time >= cut]
    else:
        raw_train, raw_test = [pd.read_csv(ROOT/'data'/f,usecols=FIELDS,dtype={'trans_num':str}) for f in ['fraudTrain.csv','fraudTest.csv']]
    history, a = clean(raw_train); test, b = clean(raw_test)
    if history.empty or test.empty or history.trans_date_trans_time.max() >= test.trans_date_trans_time.min():
        raise ValueError('Expected nonempty, chronologically separate history and test files.')
    if set(history.trans_num).intersection(test.trans_num):
        raise ValueError('Duplicate transaction IDs across source files.')
    cutoff = history.trans_date_trans_time.iloc[int(.8*len(history))].normalize()
    train = history.loc[history.trans_date_trans_time < cutoff].reset_index(drop=True)
    val = history.loc[history.trans_date_trans_time >= cutoff].reset_index(drop=True)
    for name, part in [('train',train),('validation',val),('test',test)]:
        if part.is_fraud.nunique() != 2: raise ValueError(f'{name} must have both classes.')
    return train,val,test,{'history':a,'test':b}


def choose_daily(d, score, rate):
    """Retrospective daily queue; no label access, not real-time authorization."""
    work = pd.DataFrame({'day':d.trans_date_trans_time.dt.normalize(), 'score':score, 'id':d.trans_num})
    order = work.sort_values(['day','score','id'],ascending=[True,False,True])
    rank = order.groupby('day').cumcount()
    cap = np.floor(order.groupby('day')['id'].transform('size')*rate).astype(int)
    return (rank < cap).reindex(d.index).to_numpy()


def evaluate(d, flagged, cost=COST):
    y = d.is_fraud.to_numpy().astype(bool); amt = d.amt.to_numpy()
    hit = flagged & y; fp = flagged & ~y
    gain = hit*amt*cost['prevention_fraction'] - flagged*cost['review_cost'] - fp*cost['legit_friction_cost']
    count = int(flagged.sum()); captured = float(amt[hit].sum()); total = float(amt[y].sum())
    return {'reviewed':count,'review_rate_pct':100*count/len(d),'fraud_detected':int(hit.sum()),'legitimate_reviewed':int(fp.sum()),'recall_pct':100*hit.sum()/y.sum(),'precision_pct':100*hit.sum()/count if count else 0.,'fraud_value_capture_pct':100*captured/total if total else 0.,'fraud_exposure':total,'potential_loss_avoided':captured*cost['prevention_fraction'],'review_cost':count*cost['review_cost'],'friction_cost':int(fp.sum())*cost['legit_friction_cost'],'net_benefit':float(gain.sum())}, gain


def main(mode):
    out = ROOT/'outputs'/mode; out.mkdir(parents=True,exist_ok=True)
    train,val,test,quality = read_data(mode)
    x = features(train); xv = features(val).reindex(columns=x.columns,fill_value=0); xt = features(test).reindex(columns=x.columns,fill_value=0)
    model = HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=15,learning_rate=.1,random_state=42)
    model.fit(x,train.is_fraud)
    vs = model.predict_proba(xv)[:,1]; ts = model.predict_proba(xt)[:,1]
    # Compare both risk ranking and expected-value ranking; select on validation only.
    def scores(d, prob):
        return {'Amount-only':d.amt.to_numpy(), 'Risk-score':prob,
                'Value-weighted':prob*(COST['prevention_fraction']*d.amt.to_numpy()+COST['legit_friction_cost'])}
    rows=[]
    for name, score in scores(val,vs).items():
        for rate in RATES:
            m,_=evaluate(val,choose_daily(val,score,rate)); rows.append({'policy':name,'capacity_pct':100*rate,**m})
    scenarios=pd.DataFrame(rows); scenarios.to_csv(out/'validation_scenarios.csv',index=False)
    winner=scenarios.loc[scenarios.net_benefit.idxmax()]
    rate = float(winner.capacity_pct/100)
    selected = str(winner.policy) if rate else 'No review'
    picks={'No review':np.zeros(len(test),dtype=bool)}
    picks.update({name:choose_daily(test,score,rate) for name,score in scores(test,ts).items()})
    outcomes={}; gains={}
    for name,flag in picks.items(): outcomes[name],gains[name]=evaluate(test,flag)
    pd.DataFrame.from_dict(outcomes,orient='index').rename_axis('policy').reset_index().to_csv(out/'test_policy_comparison.csv',index=False)
    # Paired day bootstrap: descriptive uncertainty, not causal evidence.
    daily=pd.Series(gains[selected]-gains['Amount-only']).groupby(test.trans_date_trans_time.dt.normalize()).sum().to_numpy()
    rng=np.random.default_rng(42); boot=rng.choice(daily,size=(2000,len(daily)),replace=True).sum(axis=1)
    interval=np.quantile(boot,[.025,.975]).tolist()
    sensitivity=[]
    for capture in [.5,.8,1.0]:
        for review_cost in [.5,1.,2.]:
            for friction in [1.,3.]:
                cost={'prevention_fraction':capture,'review_cost':review_cost,'legit_friction_cost':friction}
                m,_=evaluate(test,picks[selected],cost); b,_=evaluate(test,picks['Amount-only'],cost)
                sensitivity.append({**cost,'selected_policy':selected,'selected_net_benefit':m['net_benefit'],'amount_net_benefit':b['net_benefit'],'incremental_benefit':m['net_benefit']-b['net_benefit']})
    pd.DataFrame(sensitivity).to_csv(out/'cost_sensitivity.csv',index=False)
    # SQL uses only nonidentifying, necessary fields, on the holdout period.
    safe=test[['trans_date_trans_time','category','amt','is_fraud']].rename(columns={'trans_date_trans_time':'transaction_time','category':'merchant_category','amt':'amount'})
    with sqlite3.connect(':memory:') as con:
        safe.to_sql('transactions',con,index=False)
        for query in (ROOT/'sql').glob('*.sql'):
            pd.read_sql_query(query.read_text(),con).to_csv(out/(query.stem+'.csv'),index=False)
    monitoring = pd.DataFrame({'date':test.trans_date_trans_time.dt.normalize(),'fraud':test.is_fraud,'flag':picks[selected],'caught':picks[selected] & test.is_fraud.astype(bool),'gain':gains[selected],'amount':test.amt,'fraud_amount':test.amt*test.is_fraud})
    monitoring=monitoring.groupby('date',as_index=False).agg(transactions=('fraud','size'),fraud_count=('fraud','sum'),reviewed=('flag','sum'),fraud_detected=('caught','sum'),net_benefit=('gain','sum'),payment_volume=('amount','sum'),fraud_amount=('fraud_amount','sum'))
    monitoring.to_csv(out/'daily_monitoring.csv',index=False)
    summary={'source': 'Custom synthetic demo (not Kaggle)' if mode=='demo' else 'Kaggle Sparkov synthetic card transactions', 'quality':quality,'train_rows':len(train),'validation_rows':len(val),'test_rows':len(test),'test_start':str(test.trans_date_trans_time.min()),'test_end':str(test.trans_date_trans_time.max()),'test_fraud_rate_pct':float(100*test.is_fraud.mean()),'roc_auc':float(roc_auc_score(test.is_fraud,ts)),'average_precision':float(average_precision_score(test.is_fraud,ts)),'selected_policy':selected,'selected_daily_capacity_pct':100*rate,'assumptions':COST,'test_policies':outcomes,'selected_vs_amount_bootstrap_95_interval':interval}
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    merchant=pd.read_csv(out/'merchant_kpis.csv'); monthly=pd.read_csv(out/'monthly_kpis.csv')
    fig,ax=plt.subplots(2,2,figsize=(13,8),layout='constrained')
    fig.suptitle('Payment Network Risk & Strategy | '+mode.upper()+' (synthetic data)',fontsize=17,fontweight='bold')
    ax[0,0].barh(merchant.merchant_category,merchant.payment_volume/1000,color='#24658a'); ax[0,0].invert_yaxis(); ax[0,0].set(title='Merchant category payment volume',xlabel='USD thousands')
    top=merchant.sort_values('fraud_amount_bps',ascending=False).head(8)
    ax[0,1].barh(top.merchant_category,top.fraud_amount_bps,color='#b56b37'); ax[0,1].invert_yaxis(); ax[0,1].set(title='Fraud exposure by merchant category',xlabel='Basis points of payment value')
    precision,recall,_=precision_recall_curve(test.is_fraud,ts); ax[1,0].plot(recall,precision,color='#24658a',label=f"AP = {summary['average_precision']:.3f}"); ax[1,0].axhline(test.is_fraud.mean(),ls='--',color='gray',label='Base fraud rate'); ax[1,0].set(title='Holdout precision–recall curve',xlabel='Recall',ylabel='Precision',ylim=(0,1.02)); ax[1,0].legend()
    ax[1,1].bar(list(outcomes),[v['net_benefit'] for v in outcomes.values()],color=['#a9a9a9','#b56b37','#24658a','#43836b']); ax[1,1].axhline(0,color='gray',lw=.8); ax[1,1].set(title='Modeled net benefit vs. no review',ylabel='USD, assumed costs'); ax[1,1].tick_params(axis='x',labelrotation=10)
    fig.savefig(out/'executive_dashboard.png',dpi=160); plt.close(fig)
    print(json.dumps(summary,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--mode',choices=['demo','kaggle'],default='demo'); main(parser.parse_args().mode)
