import axios from "axios";

const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

const api = axios.create({ baseURL: BASE });

export async function fetchAnomalies({ limit = 500, offset = 0, severity = null, status = null } = {}) {
  const params = { limit, offset };
  if (severity) params.severity = severity;
  if (status) params.status = status;
  const res = await api.get("/anomalies", { params });
  // backend may return array directly or { anomalies: [...], total: N }
  return Array.isArray(res.data) ? res.data : (res.data.anomalies || []);
}

export async function fetchSHAP(id) {
  const res = await api.get(`/anomalies/${id}/explain`);
  return res.data;
}

export async function fetchLLM(id) {
  const res = await api.get(`/anomalies/${id}/llm`);
  return res.data;
}

export async function fetchHealth() {
  const res = await api.get("/health");
  return res.data;
}