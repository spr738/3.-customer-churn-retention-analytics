# Customer Churn and Retention Analytics

An analyst case study combining SQL segmentation, an interpretable logistic baseline, holdout evaluation and an interactive HTML dashboard. Checked-in results use seeded synthetic data.

## Run

Python 3.10+ is sufficient.

```bash
python analysis.py
python -m unittest discover -s tests
```

Open `results/demo/dashboard.html`. Import the result CSVs into Power BI or Tableau for additional visualization.

## Input

Download the [IBM Telco Customer Churn sample](https://github.com/IBM/telco-customer-churn-on-icp4d) under its applicable terms, or supply a CSV with `customer_id,tenure,monthly_charges,contract,churn`. IBM-style columns customerID, tenure, MonthlyCharges, Contract and Churn are supported. The canonical churn flag is 0 or 1. Contract values are Month-to-month, One year or Two year.

```bash
python analysis.py --input data/raw/telco.csv --out results/local
```

## Method

SQL summarizes observed churn by contract and tenure band. A regularized logistic model uses tenure, monthly charges and contract. An 80/20 seeded customer split is used for evaluation. Feature scaling is fitted on the training set only. Precision and recall use a 0.5 threshold. Zero denominators produce zero for the corresponding metric.

The snapshot cannot establish future churn or causal effects of interventions. Use a time-based validation set and controlled retention experiments before operational deployment.

## Recommendations

Review high-churn contract and tenure groups. Test targeted onboarding and contract offers with a randomized holdout. Compare incremental retained margin against offer cost.

## Outputs

The demo folder contains aggregate CSV tables and an interactive report. SQL is in `sql/segments.sql`. Raw data and local outputs are excluded from Git.

## Tableau workbook

`portfolio.twb` is an editable workbook draft referencing the demo CSVs. If prompted, point Tableau to `results/demo`. Regenerate with `python tableau.py` or use `python tableau.py --absolute` for local paths. The XML was generated locally and has not been visually verified in Tableau Desktop.

See `results/demo/recommendations.md` for the business memo.
