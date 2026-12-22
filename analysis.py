import argparse
import csv
import math
import random
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FIELDS = ['customer_id', 'tenure', 'monthly_charges', 'contract', 'churn']


def sample_rows():
    rng = random.Random(19)
    for i in range(3000):
        tenure = rng.randrange(1, 73)
        charges = round(rng.uniform(20, 120), 2)
        contract = rng.choice(['Month-to-month', 'One year', 'Two year'])
        z = -1.1 - .035 * tenure + .018 * (charges - 65) + (1.1 if contract == 'Month-to-month' else 0)
        churn = int(rng.random() < 1 / (1 + math.exp(-z)))
        yield dict(zip(FIELDS, [f'C{i:05}', tenure, charges, contract, churn]))


def read_rows(path):
    if path is None:
        yield from sample_rows()
        return
    # Supports the IBM Telco CSV column names or the canonical schema.
    with path.open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            if 'customerID' in row:
                row = dict(zip(FIELDS, [row['customerID'], row['tenure'], row['MonthlyCharges'], row['Contract'],
                                        {'Yes': 1, 'No': 0}[row['Churn']]]))
            yield row


def sigmoid(x):
    return 1 / (1 + math.exp(-max(-40, min(40, x))))


def fit(train):
    # Fixed feature definitions and training-only scaling prevent holdout leakage.
    means = [sum(r[k] for r in train) / len(train) for k in ('tenure', 'monthly_charges')]
    scales = [max(1, (sum((r[k]-m)**2 for r in train)/len(train))**.5)
              for k, m in zip(('tenure', 'monthly_charges'), means)]
    def features(r):
        return [1, (r['tenure']-means[0])/scales[0], (r['monthly_charges']-means[1])/scales[1],
                int(r['contract'] == 'Month-to-month'), int(r['contract'] == 'One year')]
    data = [(features(r), r['churn']) for r in train]
    weights = [0.] * 5
    for _ in range(400):
        grad = [0.] * 5
        for x, y in data:
            err = sigmoid(sum(w*v for w, v in zip(weights, x))) - y
            for j in range(5):
                grad[j] += err * x[j]
        weights = [w - .15 * (g / len(data) + (.01*w if j else 0))
                   for j, (w, g) in enumerate(zip(weights, grad))]
    return lambda r: sigmoid(sum(w*v for w, v in zip(weights, features(r))))


def analyze(path, out):
    out.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect('')
    db.execute('CREATE TABLE customers(customer_id TEXT PRIMARY KEY, tenure INTEGER, monthly_charges REAL, contract TEXT, churn INTEGER)')
    def validated():
        for r in read_rows(path):
            tenure, charge, churn = int(r['tenure']), float(r['monthly_charges']), int(r['churn'])
            if tenure < 0 or charge < 0 or churn not in (0, 1) or r['contract'] not in ('Month-to-month', 'One year', 'Two year'):
                raise ValueError('Invalid customer record')
            yield r['customer_id'], tenure, charge, r['contract'], churn
    db.executemany('INSERT INTO customers VALUES (?,?,?,?,?)', validated())
    db.row_factory = sqlite3.Row
    customers = [dict(r) for r in db.execute('SELECT * FROM customers ORDER BY customer_id')]
    if len(customers) < 10:
        raise ValueError('At least 10 customers required')
    random.Random(42).shuffle(customers)
    split = int(len(customers)*.8)
    predict = fit(customers[:split])
    holdout = customers[split:]
    tp = fp = tn = fn = 0
    for r in holdout:
        predicted = predict(r) >= .5
        if predicted and r['churn']: tp += 1
        elif predicted: fp += 1
        elif r['churn']: fn += 1
        else: tn += 1
    metrics = [dict(holdout=len(holdout), true_positive=tp, false_positive=fp, true_negative=tn,
                    false_negative=fn, precision=round(tp/max(1,tp+fp), 4),
                    recall=round(tp/max(1,tp+fn), 4), accuracy=round((tp+tn)/len(holdout), 4))]
    db.executescript((ROOT / 'sql' / 'segments.sql').read_text())
    results = {'contract_segments': [dict(r) for r in db.execute('SELECT * FROM contract_segments ORDER BY churn_rate DESC')],
               'tenure_segments': [dict(r) for r in db.execute('SELECT * FROM tenure_segments ORDER BY tenure_band')],
               'model_holdout': metrics}
    for name, rows in results.items():
        with (out / (name + '.csv')).open('w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    from dashboard import render
    render('Customer churn and retention', results, out / 'dashboard.html')
    db.close()
    return results


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--input', type=Path)
    p.add_argument('--out', type=Path, default=ROOT / 'results' / 'demo')
    a = p.parse_args()
    analyze(a.input, a.out)
