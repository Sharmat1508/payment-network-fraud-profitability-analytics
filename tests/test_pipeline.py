import unittest
import numpy as np
import pandas as pd
from src.run import demo, clean, choose_daily, evaluate, features

class PipelineTests(unittest.TestCase):
    def test_cleaning_and_features(self):
        raw=demo(1000)
        dirty=pd.concat([raw,raw.iloc[:1]],ignore_index=True)
        dirty.loc[1,'amt']=-5
        d,q=clean(dirty)
        self.assertEqual(q['removed_rows'],2)
        self.assertTrue(d.trans_num.is_unique)
        self.assertTrue(np.isfinite(features(d).to_numpy()).all())
    def test_capacity_and_economics(self):
        d=pd.DataFrame({'trans_date_trans_time':pd.to_datetime(['2025-01-01']*4),'trans_num':['a','b','c','d'],'amt':[100.,50.,20.,10.],'is_fraud':[1,0,1,0]})
        flag=choose_daily(d,d.amt.to_numpy(),.5)
        self.assertEqual(flag.sum(),2)
        m,_=evaluate(d,flag)
        self.assertAlmostEqual(m['net_benefit'],78.)
        self.assertEqual(m['fraud_detected'],1)
        self.assertEqual(m['legitimate_reviewed'],1)
        self.assertEqual(evaluate(d,np.zeros(4,dtype=bool))[0]['net_benefit'],0)
if __name__=='__main__': unittest.main()
