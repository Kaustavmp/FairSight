import { useMemo } from "react";
import { ApprovalRatesChart, FairnessRadar } from "../components/Charts";
import { useOrgCollection } from "../hooks/useOrgCollection";

export default function DashboardPage() {
  const { data: analyses, loading } = useOrgCollection("analyses");
  const latest = analyses[0];

  const radar = useMemo(() => latest?.fairnessScores || [], [latest]);

  if (loading) {
    return <div className="panel">Loading dashboard...</div>;
  }

  return (
    <div className="page-grid">
      <section className="panel summary-grid">
        <div>
          <p className="eyebrow">Overall fairness score</p>
          <div className="metric-xl">{latest?.overallFairnessScore ?? "--"}</div>
        </div>
        <div>
          <p className="eyebrow">Groups analyzed</p>
          <div className="metric-xl">{latest?.groupsAnalyzed ?? 0}</div>
        </div>
        <div>
          <p className="eyebrow">Flagged features</p>
          <div className="metric-xl">{latest?.flaggedFeatures ?? 0}</div>
        </div>
      </section>
      <section className="panel">
        <h3>Approval rates by group</h3>
        <ApprovalRatesChart data={latest?.approvalRates || []} />
      </section>
      <section className="panel">
        <h3>Fairness profile</h3>
        <FairnessRadar data={radar} />
      </section>
      <section className="panel">
        <h3>Proxy heatmap</h3>
        <div className="heatmap">
          {(latest?.heatmap || []).map((cell) => (
            <div key={`${cell.feature}-${cell.protected_attribute}`} className="heatmap-row">
              <span>{cell.feature}</span>
              <span>{cell.protected_attribute}</span>
              <span>{cell.correlation}</span>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

