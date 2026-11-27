import type { ReactNode } from "react";

export const MODEL: Record<string, { name: string; color: string }> = {
  seasonal_naive: { name: "Seasonal naive", color: "#eb6834" },
  ets: { name: "ETS", color: "#1baf7a" },
  lightgbm: { name: "LightGBM", color: "#2a78d6" },
};

export const Header = ({ title, sub }: { title: string; sub: string }) => (
  <header><h1>{title}</h1><p>{sub}</p></header>
);

export const Card = ({ title, children }: { title?: string; children: ReactNode }) => (
  <section className="card">{title && <h2>{title}</h2>}{children}</section>
);

export const Stat = ({ label, value, hint }: { label: string; value: string; hint?: string }) => (
  <div className="card stat"><span>{label}</span><strong>{value}</strong>{hint && <small>{hint}</small>}</div>
);

export function Table({ head, rows }: { head: string[]; rows: (string | number)[][] }) {
  return (
    <div className="scroll">
      <table>
        <thead><tr>{head.map((h) => <th key={h}>{h}</th>)}</tr></thead>
        <tbody>{rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j}>{c}</td>)}</tr>)}</tbody>
      </table>
    </div>
  );
}
