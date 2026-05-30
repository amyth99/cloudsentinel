import pandas as pd
from ml.features import engineer_features
from ml.detectors.iqr_detector import IQRDetector

df = pd.read_csv('data/synthetic_billing.csv')
featured = engineer_features(df)

for m in [1.2, 1.0, 0.8]:
    det = IQRDetector(multiplier=m, window=30)
    result = det.detect(featured)
    tp = ((result['iqr_anomaly']) & (result['is_anomaly'])).sum()
    fp = ((result['iqr_anomaly']) & (~result['is_anomaly'])).sum()
    fn = ((~result['iqr_anomaly']) & (result['is_anomaly'])).sum()
    p = tp/(tp+fp) if (tp+fp)>0 else 0
    r = tp/(tp+fn) if (tp+fn)>0 else 0
    f1 = 2*p*r/(p+r) if (p+r)>0 else 0
    flagged = result['iqr_anomaly'].sum()
    print(f'multiplier={m}  flagged={flagged}  P:{p:.3f}  R:{r:.3f}  F1:{f1:.3f}')
