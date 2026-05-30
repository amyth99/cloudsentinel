import pandas as pd
from ml.features import engineer_features
from ml.detectors.isolation_forest import IsolationForestDetector
from ml.detectors.iqr_detector import IQRDetector
from ml.detectors.zscore import ZScoreDetector
from ml.explainer import compute_shap_for_anomalies, format_shap_summary

df = pd.read_csv('data/synthetic_billing.csv')
featured = engineer_features(df)
featured = ZScoreDetector(threshold=3.0).detect(featured)
ifd = IsolationForestDetector(contamination=0.05)
featured = ifd.detect(featured)
featured = IQRDetector(multiplier=1.5, window=30).detect(featured)

anomaly_mask = featured['iqr_anomaly'] | (featured['zscore_anomaly'] & featured['iforest_anomaly'])
n_anom = anomaly_mask.sum()
print(f'Computing SHAP for {n_anom} anomalies...')

shap_result = compute_shap_for_anomalies(ifd, featured, anomaly_mask)
has_shap = (shap_result['shap_json'] != '').sum()
print(f'SHAP computed for {has_shap}/{n_anom} anomalies')

examples = shap_result[shap_result['shap_json'] != ''].head(3)
for idx in examples.index:
    top5 = shap_result.at[idx, 'shap_top5']
    summary = format_shap_summary(top5)
    sid = featured.at[idx, 'service_id']
    bdate = featured.at[idx, 'billing_date']
    print(f'\nRow {idx} | {sid} | {bdate}')
    print(f'  {summary}')
    for item in top5:
        fname = item['feature']
        sval = item['shap_value']
        direction = item['direction']
        print(f'    {fname:20s} SHAP={sval:+.4f} ({direction})')
