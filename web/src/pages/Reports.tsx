import { useState } from "react";
import {
  Bar, BarChart, CartesianGrid, Cell, LabelList, Legend, ResponsiveContainer, Scatter, ScatterChart,
  Tooltip, XAxis, YAxis,
} from "recharts";
import { API, type Metric, type Results } from "../api";
import { Card, Header, MODEL, Stat, Table } from "../components";

const f = (v: number, d = 3) => v.toFixed(d);
const pct = (v: number) => (v * 100).toFixed(1) + "%";
const signed = (v: number) => (v > 0 ? "+" : "") + f(v, 1) + "%";
const HEAD = ["Weighted RMSSE", "Mean RMSSE", "Pinball 0.1", "Pinball 0.5", "Pinball 0.9", "Coverage"];
const metricRows = (rows: Metric[], first: (m: Metric) => string[]) =>
  rows.map((m) => [...first(m), f(m.wrmsse_subset), f(m.rmsse_mean), f(m.pinball_q10), f(m.pinball_q50),
    f(m.pinball_q90), pct(m.coverage_80)]);
const NOTE = "RMSSE = Root Mean Squared Scaled Error. Subset version of the M5 weighted metric; not " +
  "leaderboard-comparable. Lower is better; the coverage target is about 80%. ETS = Error, Trend, Seasonality.";

export function Overview({ r }: { r: Results }) {
  const final = r.metrics.filter((m) => m.fold === r.report_fold);
  const model = final.find((m) => m.model === "lightgbm")!;
  const policy = r.policies.find((p) => p.policy.includes("90"))!;
  return (
    <>
      <Header title="Retail demand forecasting and inventory decisions"
        sub="Probabilistic 28-day forecasts for FOODS items in three California stores, turned into reorder quantities." />
      <div className="hero"><span>Headline result</span><p>{r.headline}</p></div>
      <div className="grid">
        <Stat label="Weighted RMSSE" value={f(model.wrmsse_subset)} hint="held-out fold, subset metric" />
        <Stat label="80% interval coverage" value={pct(model.coverage_80)} hint="target about 80%" />
        <Stat label="Simulated fill rate" value={pct(policy.fill_rate)} hint="model, 90th percentile" />
        <Stat label="Simulated cost vs baseline" value={signed(policy.cost_vs_A_pct)} hint="assumed costs" />
      </div>
      <Card title={`Model comparison (${r.report_fold}, held out from tuning)`}>
        <Table head={["Model", ...HEAD]} rows={metricRows(final, (m) => [MODEL[m.model].name])} />
        <p className="note">{NOTE}</p>
      </Card>
    </>
  );
}

type Key = "wrmsse_subset" | "pinball_q50" | "pinball_q90" | "coverage_80";

export function Accuracy({ r }: { r: Results }) {
  const [dim, setDim] = useState("department");
  const [key, setKey] = useState<Key>("wrmsse_subset");
  const rows = r.breakdown.filter((m) => m.fold === r.report_fold && m.dimension === dim);
  const data = [...new Set(rows.map((m) => m.group!))].map((g) => ({
    group: g, ...Object.fromEntries(rows.filter((m) => m.group === g).map((m) => [m.model, m[key]])),
  }));
  return (
    <>
      <Header title="Accuracy" sub={`Error breakdown on ${r.report_fold}.`} />
      <Card>
        <div className="form">
          <label>Break down by
            <select value={dim} onChange={(e) => setDim(e.target.value)}>
              <option value="department">Department</option><option value="store">Store</option>
              <option value="intermittency">Intermittency</option>
            </select>
          </label>
          <label>Metric
            <select value={key} onChange={(e) => setKey(e.target.value as Key)}>
              <option value="wrmsse_subset">Weighted RMSSE</option><option value="pinball_q50">Pinball 0.5</option>
              <option value="pinball_q90">Pinball 0.9</option><option value="coverage_80">80% coverage</option>
            </select>
          </label>
        </div>
      </Card>
      <Card>
        <ResponsiveContainer width="100%" height={340}>
          <BarChart data={data}>
            <CartesianGrid vertical={false} stroke="var(--line)" />
            <XAxis dataKey="group" /><YAxis /><Tooltip formatter={(v) => f(Number(v))} /><Legend />
            {Object.entries(MODEL).map(([id, m]) => (
              <Bar key={id} dataKey={id} name={m.name} fill={m.color} radius={[4, 4, 0, 0]} />
            ))}
          </BarChart>
        </ResponsiveContainer>
      </Card>
      <Card title="All metrics">
        <Table head={["Group", "Model", ...HEAD]} rows={metricRows(rows, (m) => [m.group!, MODEL[m.model].name])} />
        <p className="note">{NOTE}</p>
      </Card>
    </>
  );
}

export function Inventory({ r }: { r: Results }) {
  const policies = [...new Set(r.sensitivity.map((s) => s.policy))].filter((p) => p.startsWith("B"));
  const [policy, setPolicy] = useState(policies.find((p) => p.includes("90")) ?? policies[0]);
  const holding = [...new Set(r.sensitivity.map((s) => s.holding_pct_per_day))];
  const margin = [...new Set(r.sensitivity.map((s) => s.margin_pct))];
  const cell = (h: number, m: number) => r.sensitivity.find(
    (s) => s.policy === policy && s.holding_pct_per_day === h && s.margin_pct === m)!.cost_vs_A_pct;
  const shade = (v: number) =>
    `rgba(${v < 0 ? "42,120,214" : "235,104,52"},${Math.min(Math.abs(v) / 80, 0.5)})`;
  const points = r.policies.map((p) => ({ x: p.fill_rate * 100, y: p.total_cost, name: p.policy,
    short: p.policy.startsWith("A") ? "Baseline" : p.policy.split(" ").pop() }));
  return (
    <>
      <Header title="Inventory policies"
        sub="Simulated on the held-out 28 days under assumed lead time and costs. These are not real savings." />
      <Card title="Cost vs fill rate">
        <ResponsiveContainer width="100%" height={340}>
          <ScatterChart margin={{ right: 24, top: 24 }}>
            <CartesianGrid stroke="var(--line)" />
            <XAxis type="number" dataKey="x" name="Fill rate %" domain={["auto", "auto"]}
              padding={{ left: 40, right: 56 }} tickFormatter={(v) => f(v, 1) + "%"} />
            <YAxis type="number" dataKey="y" name="Simulated cost" width={80} domain={["auto", "auto"]} />
            <Tooltip formatter={(v) => f(Number(v), 1)} />
            <Scatter data={points} isAnimationActive={false}>
              {points.map((p) => (
                <Cell key={p.name} fill={p.name.startsWith("A") ? MODEL.seasonal_naive.color : MODEL.lightgbm.color} />
              ))}
              <LabelList dataKey="short" position="top" fontSize={11} />
            </Scatter>
          </ScatterChart>
        </ResponsiveContainer>
      </Card>
      <Card title="Policy comparison">
        <Table head={["Policy", "Total cost", "Fill rate", "Stockout days", "Avg inventory (units)", "Cost vs A"]}
          rows={r.policies.map((p) => [p.policy, f(p.total_cost, 0), pct(p.fill_rate), pct(p.stockout_rate),
            f(p.avg_inventory_units, 1), signed(p.cost_vs_A_pct)])} />
      </Card>
      <Card title="Sensitivity: cost change vs Policy A">
        <div className="form">
          <label>Policy
            <select value={policy} onChange={(e) => setPolicy(e.target.value)}>
              {policies.map((p) => <option key={p}>{p}</option>)}
            </select>
          </label>
        </div>
        <div className="scroll">
          <table>
            <thead><tr><th>Holding cost per day ↓ / margin →</th>{margin.map((m) => <th key={m}>{pct(m)}</th>)}</tr></thead>
            <tbody>
              {holding.map((h) => (
                <tr key={h}>
                  <td>{(h * 100).toFixed(2)}%</td>
                  {margin.map((m) => <td key={m} style={{ background: shade(cell(h, m)) }}>{signed(cell(h, m))}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="note">Blue: cheaper than the baseline. Orange: more expensive.</p>
      </Card>
    </>
  );
}

const IMAGES = [
  ["shap_summary", "Direction of each feature's effect"],
  ["shap_high_volume", "Example: a high-volume item"],
  ["shap_slow_moving", "Example: a slow-moving item"],
];

export function Explain({ r }: { r: Results }) {
  const data = r.shap.slice(0, 10).map((s) => ({ ...s, share: s.share * 100 }));
  return (
    <>
      <Header title="Explainability"
        sub="SHAP (SHapley Additive exPlanations) shows which inputs the point model relies on. It does not prove cause and effect." />
      <Card title="Share of total feature influence">
        <ResponsiveContainer width="100%" height={360}>
          <BarChart data={data} layout="vertical" margin={{ left: 40 }}>
            <CartesianGrid horizontal={false} stroke="var(--line)" />
            <XAxis type="number" unit="%" /><YAxis type="category" dataKey="feature" width={120} />
            <Tooltip formatter={(v) => f(Number(v), 1) + "%"} />
            <Bar dataKey="share" name="Share" fill={MODEL.lightgbm.color} radius={[0, 4, 4, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </Card>
      {IMAGES.map(([file, title]) => (
        <Card key={file} title={title}><img src={`${API}/figures/${file}.png`} alt={title} /></Card>
      ))}
    </>
  );
}
