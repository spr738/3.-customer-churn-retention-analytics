CREATE VIEW contract_segments AS
SELECT contract, COUNT(*) AS customers, SUM(churn) AS churned,
       ROUND(1.0*SUM(churn)/COUNT(*),4) AS churn_rate,
       ROUND(AVG(monthly_charges),2) AS avg_monthly_charges
FROM customers GROUP BY contract;
CREATE VIEW tenure_segments AS
SELECT CASE WHEN tenure <= 12 THEN '01: 0-12 months'
            WHEN tenure <= 24 THEN '02: 13-24 months'
            WHEN tenure <= 48 THEN '03: 25-48 months'
            ELSE '04: 49+ months' END AS tenure_band,
       COUNT(*) AS customers, SUM(churn) AS churned,
       ROUND(1.0*SUM(churn)/COUNT(*),4) AS churn_rate
FROM customers GROUP BY tenure_band;
