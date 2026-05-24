import pandas as pd
from ml.features import engineer_features
df = pd.read_csv('data/synthetic_billing.csv')
featured = engineer_features(df)
print('deviation_7d stats:')
print(featured['deviation_7d'].describe())
print()
print('Max absolute deviation:', featured['deviation_7d'].abs().max())
print('Values above 3.0:', (featured['deviation_7d'].abs() > 3.0).sum())
print('Values above 2.5:', (featured['deviation_7d'].abs() > 2.5).sum())
print()
gt = featured[featured['is_anomaly']==True]
hits = (gt['deviation_7d'].abs() > 3.0).sum()
print(f'Ground truth anomalies with deviation > 3.0: {hits} / {len(gt)}')
