SELECT SUBSTR(transaction_time, 1, 7) AS month,
       COUNT(*) AS transactions,
       ROUND(SUM(amount), 2) AS payment_volume,
       SUM(is_fraud) AS fraud_count,
       ROUND(100.0 * SUM(is_fraud) / COUNT(*), 4) AS fraud_rate_pct,
       ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_amount,
       ROUND(10000.0 * SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END)
             / NULLIF(SUM(amount), 0), 2) AS fraud_amount_bps
FROM transactions
GROUP BY SUBSTR(transaction_time, 1, 7)
ORDER BY month;
