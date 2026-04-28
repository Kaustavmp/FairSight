import { httpsCallable } from "firebase/functions";
import { useState } from "react";
import { BeforeAfterLine } from "../components/Charts";
import { functions } from "../lib/firebase";

export default function SimulatorPage() {
  const [thresholdAdjustment, setThresholdAdjustment] = useState(0);
  const [reweightingStrength, setReweightingStrength] = useState(0.2);
  const [calibrationStrength, setCalibrationStrength] = useState(0.1);
  const [result, setResult] = useState(null);

  const runSimulation = async () => {
    const callable = httpsCallable(functions, "runSimulator");
    const response = await callable({
      thresholdAdjustment,
      reweightingStrength,
      calibrationStrength,
      removeFeatures: [],
      protectedAttribute: "race"
    });
    setResult(response.data);
  };

  const chartData = (result?.originalApprovalRates || []).map((row, index) => ({
    group: row.group,
    before: row.rate,
    after: result?.simulatedApprovalRates?.[index]?.rate ?? row.rate
  }));

  return (
    <div className="page-grid">
      <section className="panel">
        <h2>What-if simulator</h2>
        <label>
          Threshold
          <input
            type="range"
            min="-0.5"
            max="0.5"
            step="0.05"
            value={thresholdAdjustment}
            onChange={(e) => setThresholdAdjustment(Number(e.target.value))}
          />
        </label>
        <label>
          Reweighting
          <input
            type="range"
            min="0"
            max="1"
            step="0.05"
            value={reweightingStrength}
            onChange={(e) => setReweightingStrength(Number(e.target.value))}
          />
        </label>
        <label>
          Calibration
          <input
            type="range"
            min="0"
            max="1"
            step="0.05"
            value={calibrationStrength}
            onChange={(e) => setCalibrationStrength(Number(e.target.value))}
          />
        </label>
        <button onClick={runSimulation}>Run simulation</button>
      </section>
      <section className="panel">
        <h3>Approval rate change</h3>
        <BeforeAfterLine data={chartData} />
      </section>
    </div>
  );
}

