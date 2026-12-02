# Power BI executive dashboard (manual build)

1. Install Power BI Desktop from https://www.microsoft.com/en-us/power-platform/products/power-bi/desktop (Windows). Open a blank report.
2. Home > Get data > Text/CSV. Import `merchant_monthly_kpis.csv`, `test_policy_comparison.csv`, `daily_monitoring.csv`, and `validation_scenarios.csv` from a single output folder (`outputs/demo` or `outputs/kaggle`). Keep table names equal to file stems. Do not mix demo and Kaggle outputs.
3. In Power Query set `month` to text (YYYY-MM), `date` to date, counts to whole number, amounts and rates to decimal number. Close & Apply. These tables have distinct grains; don't create relationships between fact tables just to make a shared filter. Merchant filters apply only to the merchant table. Policy comparisons are for the entire test period.
4. Create measures (Modeling > New measure, one at a time):

```DAX
Payment Volume = SUM(merchant_monthly_kpis[payment_volume])
```
```DAX
Transaction Count = SUM(merchant_monthly_kpis[transactions])
```
```DAX
Fraud Count = SUM(merchant_monthly_kpis[fraud_count])
```
```DAX
Fraud Rate = DIVIDE([Fraud Count], [Transaction Count])
```
```DAX
Fraud Exposure BPS = 10000 * DIVIDE(SUM(merchant_monthly_kpis[fraud_amount]), [Payment Volume])
```
```DAX
Daily Review Rate = DIVIDE(SUM(daily_monitoring[reviewed]), SUM(daily_monitoring[transactions]))
```
```DAX
Daily Fraud Recall = DIVIDE(SUM(daily_monitoring[fraud_detected]), SUM(daily_monitoring[fraud_count]))
```

Format Fraud Rate, Daily Review Rate, Daily Fraud Recall as percentages. Format Payment Volume as USD. Use these weighted measures rather than averaging category rates.

5. Page 1 (Merchant Performance): four KPI cards for payment volume, transaction count, fraud rate and exposure BPS; bar charts merchant_category vs Payment Volume and Fraud Exposure BPS; line chart month vs Payment Volume; merchant and month slicers from the same table.
6. Page 2 (Fraud Strategy): clustered bar chart policy vs net_benefit from test_policy_comparison; table of policy, reviewed, fraud_detected, legitimate_reviewed, precision_pct, recall_pct, fraud_value_capture_pct; line chart capacity_pct vs net_benefit from validation_scenarios, legend policy. Label validation and test clearly. The *_pct columns already contain percentages from 0 to 100; show decimals with percent in axis title rather than multiplying them by 100 again.
7. Page 3 (Monitoring): line charts date vs Daily Review Rate and Daily Fraud Recall; column chart date vs net_benefit. Use daily_monitoring date on these visuals. Add a note about label maturity, assumed costs and synthetic data.
8. Verify totals against summary.json and CSV files. Add a prominent subtitle: Synthetic data | hypothetical review economics | retrospective evaluation. Save as payment_network_dashboard.pbix. Export report screenshots to docs/ and add them to README. No PBIX is included in the starter package.
