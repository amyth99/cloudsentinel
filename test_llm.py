import os
os.environ['GROQ_API_KEY'] = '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'

from ml.llm_explainer import generate_llm_explanation

test = {
    'service_name': 'App Service',
    'region': 'westeurope',
    'billing_date': '2025-03-25',
    'actual_cost': 520.32,
    'severity': 'CRITICAL',
    'anomaly_score': 0.87,
    'anomaly_type': 'spike',
    'shap_values': '{"actual_cost": -2.42, "cost_ratio_7d": -2.16, "deviation_7d": -2.08}'
}

result = generate_llm_explanation(test)
print('EXPLANATION:', result['llm_explanation'])
print()
print('REMEDIATION:', result['llm_remediation'])