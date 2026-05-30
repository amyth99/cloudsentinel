import pandas as pd
from ml.ensemble import EnsembleDetector

df = pd.read_csv('data/synthetic_billing.csv')

det = EnsembleDetector(skip_prophet=True, score_threshold=0.35)
result = det.run(df)

tp = ((result['ensemble_anomaly']) & (result['is_anomaly'])).sum()
fp = ((result['ensemble_anomaly']) & (~result['is_anomaly'])).sum()
fn = ((~result['ensemble_anomaly']) & (result['is_anomaly'])).sum()
p  = tp/(tp+fp) if (tp+fp)>0 else 0
r  = tp/(tp+fn) if (tp+fn)>0 else 0
f1 = 2*p*r/(p+r) if (p+r)>0 else 0

print(f'Ensemble flagged : {result["ensemble_anomaly"].sum()}')
print(f'TP:{tp}  FP:{fp}  FN:{fn}')
print(f'P:{p:.3f}  R:{r:.3f}  F1:{f1:.3f}')
print()

# Per-detector breakdown for comparison
for col, label in [
    ('zscore_anomaly',  'Z-score '),
    ('iforest_anomaly', 'IForest '),
    ('iqr_anomaly',     'IQR     '),
]:
    t = ((result[col]) & (result['is_anomaly'])).sum()
    f = ((result[col]) & (~result['is_anomaly'])).sum()
    n = ((~result[col]) & (result['is_anomaly'])).sum()
    pp = t/(t+f) if (t+f)>0 else 0
    rr = t/(t+n) if (t+n)>0 else 0
    ff = 2*pp*rr/(pp+rr) if (pp+rr)>0 else 0
    print(f'{label}  flagged={result[col].sum():4d}  P:{pp:.3f}  R:{rr:.3f}  F1:{ff:.3f}')
