SELECT SUBSTR(transaction_time, 1, 7) AS month, merchant_category,
       COUNT(*) AS transactions, SUM(amount) AS payment_volume,
       SUM(is_fraud) AS fraud_count,
       SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END) AS fraud_amount
FROM transactions GROUP BY 1, 2 ORDER BY 1, 2;
