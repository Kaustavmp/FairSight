import { useState } from "react";
import { CalibrationScatter } from "../components/Charts";
import { useOrgCollection } from "../hooks/useOrgCollection";

export default function MetricsPage() {
  const { data: analyses } = useOrgCollection("analyses");
  const [attribute, setAttribute] = useState("race");
  const latest = analyses.find((item) => item.protectedAttribute === attribute) || analyses[0];

  return (
    <div className="page-grid">
      <section className="panel toolbar">
        <h2>Fairness metrics</h2>
        <select value={attribute} onChange={(event) => setAttribute(event.target.value)}>
          <option value="race">Race</option>
          <option value="gender">Gender</option>
          <option value="age">Age</option>
          <option value="disability">Disability</option>
        </select>
      </section>
      <section className="panel metrics-grid">
        <div>
          <p className="eyebrow">Disparate impact</p>
          <div className="metric-lg">{latest?.disparateImpactRatio ?? "--"}</div>
        </div>
        <div>
          <p className="eyebrow">Equal opportunity gap</p>
          <div className="metric-lg">{latest?.equalOpportunityGap ?? "--"}</div>
        </div>
        <div>
          <p className="eyebrow">Calibration gap</p>
          <div className="metric-lg">{latest?.calibrationGap ?? "--"}</div>
        </div>
      </section>
      <section className="panel">
        <h3>Group outcomes</h3>
        <div className="list">
          {(latest?.groupDetails || []).map((item) => (
            <div key={item.group} className="list-row">
              <span>{item.group}</span>
              <span>{item.value}</span>
              <span>{item.sample_size}</span>
            </div>
          ))}
        </div>
      </section>
      <section className="panel">
        <h3>Predicted vs actual</h3>
        <CalibrationScatter data={latest?.scatterData || []} />
      </section>
    </div>
  );
}

