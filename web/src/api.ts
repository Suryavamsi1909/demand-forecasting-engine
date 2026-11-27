import { useEffect, useState } from "react";

export const API = import.meta.env.VITE_API_URL ?? "/api";

export async function call<T>(path: string, body?: unknown): Promise<T> {
  const init = body
    ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }
    : undefined;
  const res = await fetch(API + path, init);
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new Error(typeof data?.detail === "string" ? data.detail : `Request failed (${res.status})`);
  return data as T;
}

export function useApi<T>(path: string | null, body?: unknown) {
  const [state, setState] = useState<{ data?: T; error?: string }>({});
  const key = JSON.stringify([path, body]);
  useEffect(() => {
    setState({});
    if (!path) return;
    let live = true;
    call<T>(path, body)
      .then((data) => live && setState({ data }))
      .catch((e: Error) => live && setState({ error: e.message }));
    return () => { live = false; };
  }, [key]); // eslint-disable-line react-hooks/exhaustive-deps
  return state;
}

export type Items = { stores: string[]; items: string[]; min_as_of_date: string; max_as_of_date: string };
export type Metric = {
  model: string; fold: string; dimension?: string; group?: string; wrmsse_subset: number; rmsse_mean: number;
  pinball_q10: number; pinball_q50: number; pinball_q90: number; coverage_80: number;
};
export type Policy = {
  policy: string; total_cost: number; fill_rate: number; stockout_rate: number;
  avg_inventory_units: number; cost_vs_A_pct: number;
};
export type Sens = { holding_pct_per_day: number; margin_pct: number; policy: string; cost_vs_A_pct: number };
export type Results = {
  headline: string; report_fold: string; metrics: Metric[]; breakdown: Metric[]; policies: Policy[];
  sensitivity: Sens[]; shap: { feature: string; share: number }[];
};
export type Day = { date: string; q10: number; q50: number; q90: number; mean: number };
