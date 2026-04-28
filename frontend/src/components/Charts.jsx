import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  PolarAngleAxis,
  PolarGrid,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";

export function ApprovalRatesChart({ data }) {
  return (
    <ResponsiveContainer width="100%" height={280}>
      <BarChart data={data}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey="group" />
        <YAxis />
        <Tooltip />
        <Bar dataKey="rate" fill="#2563eb" />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function FairnessRadar({ data }) {
  return (
    <ResponsiveContainer width="100%" height={280}>
      <RadarChart data={data}>
        <PolarGrid />
        <PolarAngleAxis dataKey="metric" />
        <Radar dataKey="score" stroke="#0f766e" fill="#14b8a6" fillOpacity={0.4} />
        <Tooltip />
      </RadarChart>
    </ResponsiveContainer>
  );
}

export function CalibrationScatter({ data }) {
  return (
    <ResponsiveContainer width="100%" height={300}>
      <ScatterChart>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey="predicted" name="Predicted" />
        <YAxis dataKey="actual" name="Actual" />
        <Tooltip cursor={{ strokeDasharray: "3 3" }} />
        <Scatter data={data} fill="#7c3aed" />
      </ScatterChart>
    </ResponsiveContainer>
  );
}

export function BeforeAfterLine({ data }) {
  return (
    <ResponsiveContainer width="100%" height={280}>
      <LineChart data={data}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey="group" />
        <YAxis />
        <Tooltip />
        <Line type="monotone" dataKey="before" stroke="#475569" />
        <Line type="monotone" dataKey="after" stroke="#16a34a" />
      </LineChart>
    </ResponsiveContainer>
  );
}

