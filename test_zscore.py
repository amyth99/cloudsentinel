import pandas as pd
from ml.features import engineer_features
from ml.detectors.zscore import ZScoreDetector

df = pd.read_csv('data/synthetic_billing.csv')
featured = engineer_features(df)
detector = ZScoreDetector(threshold=3.0)
result = detector.detect(featured)

found = result['zscore_anomaly'].sum()
total_gt = result['is_anomaly'].sum()

tp = ((result['zscore_anomaly']) & (result['is_anomaly'])).sum()
fp = ((result['zscore_anomaly']) & (~result['is_anomaly'])).sum()
fn = ((~result['zscore_anomaly']) & (result['is_anomaly'])).sum()

precision = tp / (tp + fp) if (tp + fp) > 0 else 0
recall = tp / (tp + fn) if (tp + fn) > 0 else 0
f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0

print(f'Z-score flagged: {found}')
print(f'Ground truth anomalies: {total_gt}')
print(f'True positives: {tp}')
print(f'False positives: {fp}')
print(f'False negatives: {fn}')
print(f'Precision: {precision:.3f}')
print(f'Recall: {recall:.3f}')
print(f'F1: {f1:.3f}')
