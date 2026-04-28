import { useOrgCollection } from "../hooks/useOrgCollection";

export default function AlertsPage() {
  const { data: alerts, loading } = useOrgCollection("alerts");

  if (loading) {
    return <div className="panel">Loading alerts...</div>;
  }

  return (
    <div className="page-grid">
      {alerts.map((alert) => (
        <section key={alert.id} className="panel">
          <div className="row-between">
            <h3>{alert.title}</h3>
            <span className={`chip ${alert.severity}`}>{alert.severity}</span>
          </div>
          <p>{alert.description}</p>
          <p className="muted">Affected features: {(alert.affectedFeatures || []).join(", ") || "None"}</p>
          <p className="muted">Recommended action: {alert.recommendation}</p>
        </section>
      ))}
    </div>
  );
}

