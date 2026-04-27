import { BrowserRouter, Routes, Route, Link } from "react-router-dom";
import Dashboard from "./pages/Dashboard";
import AnomalyDetail from "./pages/AnomalyDetail";
import Evaluation from "./pages/Evaluation";

export default function App() {
  return (
    <BrowserRouter>
      {/* Navigation bar */}
      <nav style={{ 
        padding: "1rem 2rem", 
        borderBottom: "1px solid #e5e7eb",
        display: "flex", 
        gap: "1.5rem",
        backgroundColor: "#1e3a5f",
      }}>
        <span style={{ color: "white", fontWeight: "bold", marginRight: "auto" }}>
          ☁️ CloudSentinel
        </span>
        <Link to="/" style={{ color: "white", textDecoration: "none" }}>Dashboard</Link>
        <Link to="/evaluation" style={{ color: "white", textDecoration: "none" }}>Evaluation</Link>
      </nav>

      {/* Page content */}
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/anomalies/:id" element={<AnomalyDetail />} />
        <Route path="/evaluation" element={<Evaluation />} />
      </Routes>
    </BrowserRouter>
  );
}