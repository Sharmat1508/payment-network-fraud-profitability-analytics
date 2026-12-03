# Payment Network Analytics: Fraud Risk & Profitability Optimization

An independent business analytics case study in merchant performance, card transaction risk and financial decision-making. No affiliation with Capital One, Discover, PULSE or Diners Club. All transaction records are synthetic.

## Business question
Which daily fraud-review queue produces the highest modeled net benefit while keeping analyst workload fixed? Compare no review, transaction amount, predicted fraud risk, and value-weighted risk. Do not treat transaction review as a decline or an authorization decision.

## Quick start (GitHub Codespaces)

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python src/run.py --mode demo
python -m unittest discover -s tests
```

## Full external dataset
1. Download [Credit Card Transactions Fraud Detection](https://www.kaggle.com/datasets/kartik2112/fraud-detection) by kartik2112. It is generated with Sparkov, not real customer data.
2. Extract `fraudTrain.csv` and `fraudTest.csv` into `data/`. Both need labels (`is_fraud`). Do not use the similarly named competition dataset with hidden test labels. Raw data is excluded by `.gitignore`; check the source license before any redistribution.
3. Run `python src/run.py --mode kaggle`.
4. Open `outputs/kaggle/summary.json` and `executive_dashboard.png`. Full dataset results are included below.

## Method
- Python/pandas: select necessary columns, parse timestamps, validate monetary amounts, labels and coordinates, remove duplicate transaction IDs, and exclude raw names, card numbers, street addresses, etc.
- SQL (SQLite): calculate merchant-category, monthly, and merchant-month KPIs on the test period. Fraud count rate uses transaction count; fraud exposure in basis points uses fraud amount / total payment volume x 10,000.
- Model: histogram gradient boosting with log amount, hour, day of week, category and geographic distance. Only use inputs assumed available when scoring. One-hot columns are aligned to training. The model is a classification/ranking prototype, not a calibrated production probability estimate. No resampling of the test set.
- Time split: original history file is split chronologically into roughly 80% training and 20% validation by date; provided later test file is held apart. The demo uses independently generated timestamps and an explicit chronological cutoff. Select a policy and daily review capacity using validation only; compare policies at that capacity on test. The demo was used for exploratory design, so its final results are not independent confirmation of the overall design.
- Policy: retrospective daily ranking (not real-time authorizations). Value ranking uses estimated risk score x (80% of amount + $1 friction cost). With equal review costs across records, ranking by this expression prioritizes expected loss avoidance. Daily capacity is rounded down; actual review percentage may be slightly lower than target.
- Economics: potential loss avoided = 80% x flagged fraud amount. Net modeled benefit = potential loss avoided - $0.50 per review - $1 per legitimate transaction reviewed. Assume full transaction amount is gross exposure, with no other revenue/cost allocation; the cost and prevention parameters are hypothetical, not actual network economics. Compare against amount-only and no review. Sensitivity grid changes costs/prevention on fixed policies, not reoptimized policies.
- Uncertainty: paired resampling of test days compares selected and amount-only policies. The interval is descriptive, not causal or proof of live effectiveness; synthetic data and temporal dependence limit interpretation.

## Full Dataset Results

| Metric | Result |
|---|---:|
| Transactions analyzed | 1,852,394 |
| Training transactions | 1,036,895 |
| Validation transactions | 259,780 |
| Test transactions | 555,719 |
| ROC-AUC | 0.9274 |
| Average precision | 0.6413 |
| Selected strategy | Amount-only |
| Daily review capacity | 5.0% |
| Fraud value captured | 98.70% |
| Modeled net benefit | $854,941.73 |
| Incremental benefit vs amount-only | $0.00 |

All transactions are synthetic. Financial benefits are modeled
under hypothetical fraud prevention and review cost assumptions.

### Strategy Comparison

| Strategy | Fraud Value Captured | Modeled Net Benefit |
|---|---:|---:|
| No review | 0.00% | $0.00 |
| Amount-only | 98.70% | $854,941.73 |
| Risk-score | 91.63% | $791,072.53 |
| Value-weighted | 92.45% | $798,443.24 |

## Interactive Power BI Dashboard

Developed an interactive Power BI report to evaluate payment volume, merchant performance, fraud exposure, and transaction trends using synthetic payment data.

![Merchant Performance Dashboard](merchant_performance_dashboard.png)

<img width="1350" height="763" alt="image" src="https://github.com/user-attachments/assets/cc19895b-1b2d-436d-a945-9dd7eba219ac" />


The Merchant Performance page is complete. Additional fraud strategy and risk monitoring pages are planned.

## Outputs
- `summary.json`: quality, train/validation/test rows, model metrics, chosen policy, test outcomes, paired-day uncertainty.
- `merchant_kpis.csv`, `monthly_kpis.csv`, `merchant_monthly_kpis.csv`: SQL-derived aggregates.
- `validation_scenarios.csv`: policy and capacity grid on validation only.
- `test_policy_comparison.csv`: same-capacity retrospective test evaluation.
- `daily_monitoring.csv`: observed transaction counts, volume, fraud, reviews, captured cases and modeled benefit by day.
- `cost_sensitivity.csv`: alternative economic assumptions.
- `executive_dashboard.png`: merchant volume, fraud exposure, precision-recall, policy economics.

## Recommendations and monitoring
The value-weighted policy is promising in the exploratory demo, but do not deploy it based on synthetic evidence. Review queues need a realistic budget and customer-friction estimates. Run a shadow pilot against the existing review process, then a controlled trial with risk, operations and finance partners. Monitor daily review capacity, weekly recall and precision after labels mature, monthly fraud value bps, modeled vs realized benefit, false-positive rates by merchant category, and drift in transaction amounts, category mix and scores. Define escalation thresholds with stakeholders; e.g., alert if review volume exceeds agreed capacity or precision drops by 20% relative to the pilot baseline for two mature weeks. Revalidate when cost assumptions or transaction mix change. Do not infer actual partner, network, approval, chargeback or cross-border performance: the source does not provide these fields.

## Industry research
- [Federal Reserve Payments Study: 2015–24 topline data](https://www.federalreserve.gov/paymentsystems/frps_cy2015_24_topline.htm): 236.6 billion noncash payments in 2024; card payments drove much of the growth. Context only, not model training data.
- [Discover Network](https://www.discoverglobalnetwork.com/about-us/about-discover-network/): merchant acceptance and network context.
- [Kansas City Fed: Card-present and card-not-present fraud rates](https://www.kansascityfed.org/research/payments-system-research-briefings/new-data-on-card-present-and-card-not-present-fraud-rates-in-the-united-states/): payment risk and loss-allocation context. Synthetic fraud exposure here is not a network loss benchmark.

