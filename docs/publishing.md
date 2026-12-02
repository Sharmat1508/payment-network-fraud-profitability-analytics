# Publishing checklist

- Run the demo and unit tests. Download the Kaggle data and run full mode if possible. Verify summary.json and update README with actual results and limitations.
- Review SQL, model and cost assumptions; be ready to explain why a chronological split, average precision and an equal-capacity baseline matter.
- If using Power BI, follow the separate walkthrough and verify measures. Add screenshots, not raw transaction data.
- On github.com create a new public repository `payment-network-fraud-profitability-analytics`. Do not initialize with a README if using the command line below.
- Install Git from https://git-scm.com/downloads if needed. In the extracted folder run:

```bash
git init
git add .
git status
git commit -m "Build payment network fraud and merchant analytics case study"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/payment-network-fraud-profitability-analytics.git
git push -u origin main
```

Replace YOUR_USERNAME. Authenticate in the browser when prompted. If Git asks for your identity, set `git config user.name "Your Name"` and `git config user.email "YOUR_EMAIL"` (a GitHub noreply address is fine). If you prefer no Git, create the repository on GitHub and use Add file > Upload files to upload the extracted files and subfolders, not the ZIP or `.venv`, and exclude raw CSVs under data/. 

- Suggested GitHub description: SQL and Python case study comparing merchant payment KPIs, fraud risk models and value-based review strategies with simulated economics.
- Suggested topics: payment-analytics, fraud-detection, sql, python, business-analytics, risk-modeling, merchant-analytics.
