"""
LLM-based natural language explanation generator for CloudSentinel anomalies.

Uses Groq (free tier) with llama-3.1-8b-instant for fast, zero-cost inference.
Falls back gracefully if API key is missing or call fails — detection pipeline
never breaks because of LLM failures.
"""

import os
import json
import logging
from typing import Optional

logger = logging.getLogger(__name__)


def _build_prompt(anomaly: dict) -> str:
    shap_text = ""
    if anomaly.get("shap_values"):
        try:
            shap_dict = (
                json.loads(anomaly["shap_values"])
                if isinstance(anomaly["shap_values"], str)
                else anomaly["shap_values"]
            )
            top = sorted(shap_dict.items(), key=lambda x: abs(x[1]), reverse=True)[:4]
            shap_text = "\n".join(
                f"  - {feat}: {'above' if val > 0 else 'below'} normal (SHAP={val:.3f})"
                for feat, val in top
            )
        except Exception:
            shap_text = "  - SHAP data unavailable"
    else:
        shap_text = "  - SHAP data unavailable"

    return f"""You are analyzing a cloud cost anomaly detected in a Microsoft Azure billing system.

Anomaly details:
- Service: {anomaly.get('service_name', 'Unknown')}
- Region: {anomaly.get('region', 'Unknown')}
- Date: {anomaly.get('billing_date', 'Unknown')}
- Actual cost: ${anomaly.get('actual_cost', 0):.2f}
- Severity: {anomaly.get('severity', 'UNKNOWN')}
- Anomaly score: {anomaly.get('anomaly_score', 0):.3f}
- Anomaly type: {anomaly.get('anomaly_type', 'unknown')}

Top contributing features (SHAP explainability):
{shap_text}

Respond ONLY with a valid JSON object. No markdown, no code fences, no preamble.
{{
  "explanation": "2-3 sentence plain English explanation of why this cost is anomalous, referencing the service and SHAP features.",
  "remediation": "2-3 concrete actionable steps an Azure engineer should take to investigate this."
}}"""


def _fallback(anomaly: dict, reason: str) -> dict:
    return {
        "llm_explanation": (
            f"Anomaly detected for {anomaly.get('service_name', 'unknown service')} "
            f"on {anomaly.get('billing_date')} with severity {anomaly.get('severity')}. "
            f"LLM explanation unavailable: {reason}."
        ),
        "llm_remediation": (
            "Review the cost record in Azure Cost Management. "
            "Check for unexpected resource scaling, idle provisioned resources, "
            "or unintended deployments around this date."
        ),
    }


def generate_llm_explanation(anomaly: dict) -> dict:
    """
    Generate explanation + remediation using Groq (free tier).
    Returns dict with keys: llm_explanation, llm_remediation.
    Never raises — always returns usable strings.
    """
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        logger.warning("GROQ_API_KEY not set — using fallback text")
        return _fallback(anomaly, "API key not configured")

    try:
        from groq import Groq

        client = Groq(api_key=api_key)

        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {
                    "role": "system",
                    "content": "You are a cloud cost analysis assistant. Always respond with valid JSON only.",
                },
                {
                    "role": "user",
                    "content": _build_prompt(anomaly),
                },
            ],
            max_tokens=300,
            temperature=0.3,  # Low temp = consistent, factual output
        )

        raw = response.choices[0].message.content.strip()

        # Strip markdown fences if model wraps response despite instructions
        if raw.startswith("```"):
            parts = raw.split("```")
            raw = parts[1] if len(parts) > 1 else raw
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()

        parsed = json.loads(raw)

        explanation = parsed.get("explanation") or "No explanation returned."
        remediation = parsed.get("remediation") or "No remediation returned."

        # Model sometimes returns a list despite instructions — flatten it
        if isinstance(explanation, list):
            explanation = " ".join(explanation)
        if isinstance(remediation, list):
            remediation = "\n".join(f"{i+1}. {s}" for i, s in enumerate(remediation))

        return {
            "llm_explanation": explanation,
            "llm_remediation": remediation,
        }

    except json.JSONDecodeError as e:
        logger.error(f"Groq returned non-JSON: {e}")
        return _fallback(anomaly, "model returned invalid JSON")

    except Exception as e:
        logger.error(f"Groq API call failed: {e}")
        return _fallback(anomaly, str(e))