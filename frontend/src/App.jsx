import { BrowserRouter, Routes, Route, Link, useLocation } from "react-router-dom";
import Dashboard from "./pages/Dashboard";
import AnomalyDetail from "./pages/AnomalyDetail";
import Evaluation from "./pages/Evaluation";

function Nav() {
  const loc = useLocation();
  const link = (to, label) => (
    <Link to={to} style={{
      color: loc.pathname === to ? "#a5b4fc" : "#94a3b8",
      textDecoration: "none", fontSize: "0.88rem", fontWeight: loc.pathname === to ? 600 : 400,
      borderBottom: loc.pathname === to ? "2px solid #6366f1" : "2px solid transparent",
      paddingBottom: "2px", transition: "color 0.15s"
    }}>{label}</Link>
  );
  return (
    <nav style={{
      padding: "0.9rem 2rem", borderBottom: "1px solid #1e1e2e",
      display: "flex", gap: "1.5rem", alignItems: "center",
      background: "#0d0d1a", position: "sticky", top: 0, zIndex: 100
    }}>
      <span style={{ color: "#6366f1", fontWeight: 700, fontSize: "1rem", marginRight: "auto" }}>
        ☁ CloudSentinel
      </span>
      {link("/", "Dashboard")}
      {link("/evaluation", "Evaluation")}
    </nav>
  );
}

function Footer() {
  return (
    <footer style={{
      borderTop: "1px solid #1a1a2e",
      padding: "1.25rem 2rem",
      textAlign: "center",
      lineHeight: 1.6,
      marginTop: "1rem"
    }}>
      <div style={{ color: "#64748b", fontSize: "0.74rem", fontWeight: 500 }}>
        Amith Geo Jose (202217B2017)
      </div>
      <div style={{ color: "#475569", fontSize: "0.7rem" }}>
        Capstone Project
      </div>
    </footer>
  );
}

export default function App() {
  return (
    <div style={{ minHeight: "100vh", background: "#0d0d1a", display: "flex", flexDirection: "column" }}>
      <BrowserRouter>
        <Nav />
        <div style={{ flex: 1 }}>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/anomalies/:id" element={<AnomalyDetail />} />
            <Route path="/evaluation" element={<Evaluation />} />
          </Routes>
        </div>
        <Footer />
      </BrowserRouter>
    </div>
  );
}
