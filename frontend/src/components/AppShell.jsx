import { NavLink, Outlet } from "react-router-dom";
import { useState } from "react";
import { useAuth } from "../contexts/AuthContext";
import { httpsCallable } from "firebase/functions";
import { functions } from "../lib/firebase";
import GeminiChat from "./GeminiChat";

const navItems = [
  ["Dashboard", "/"],
  ["Metrics", "/metrics"],
  ["Alerts", "/alerts"],
  ["Simulator", "/simulator"],
  ["Upload", "/upload"],
  ["Remediations", "/remediations"]
];

export default function AppShell() {
  const { user, logout } = useAuth();
  const [starting, setStarting] = useState(false);

  const startServer = async () => {
    setStarting(true);
    try {
      const callable = httpsCallable(functions, "startServer");
      const response = await callable({});
      alert("Server started successfully!");
    } catch (error) {
      alert("Failed to start server: " + error.message);
    } finally {
      setStarting(false);
    }
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div>
          <p className="eyebrow">FairSight</p>
          <h1>Bias review workspace</h1>
        </div>
        <nav className="nav-list">
          {navItems.map(([label, path]) => (
            <NavLink
              key={path}
              to={path}
              end={path === "/"}
              className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
            >
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="user-card">
          <div>{user?.email}</div>
          <button className="secondary-button" onClick={startServer} disabled={starting}>
            {starting ? "Starting..." : "START Server"}
          </button>
          <button className="secondary-button" onClick={logout}>
            Sign out
          </button>
        </div>
      </aside>
      <main className="content">
        <Outlet />
      </main>
      <GeminiChat />
    </div>
  );
}

