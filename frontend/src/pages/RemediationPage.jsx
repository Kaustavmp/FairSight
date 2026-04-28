import { useOrgCollection } from "../hooks/useOrgCollection";

export default function RemediationPage() {
  const { data: remediations } = useOrgCollection("remediations");

  return (
    <div className="page-grid">
      {remediations.map((item) => (
        <section key={item.id} className="panel">
          <div className="row-between">
            <h3>{item.title}</h3>
            <span className="chip info">{item.type}</span>
          </div>
          <p>{item.description}</p>
          <p className="muted">Expected DI improvement: {item.expectedDiImprovement}</p>
        </section>
      ))}
    </div>
  );
}

