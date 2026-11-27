import { useEffect, useState, type FormEvent } from "react";
import { Area, CartesianGrid, ComposedChart, Legend, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { call, useApi, type Day, type Items } from "../api";
import { Card, Header, Stat, Table } from "../components";

function useSelection() {
  const items = useApi<Items>("/items");
  const [store, setStore] = useState("");
  const [item, setItem] = useState("");
  const [date, setDate] = useState("");
  useEffect(() => {
    if (!items.data) return;
    setStore(items.data.stores[0]);
    setItem(items.data.items.includes("FOODS_3_090") ? "FOODS_3_090" : items.data.items[0]);
    setDate(items.data.min_as_of_date);
  }, [items.data]);
  const d = items.data;
  const fields = d ? (
    <>
      <label>Store
        <select value={store} onChange={(e) => setStore(e.target.value)}>
          {d.stores.map((s) => <option key={s}>{s}</option>)}
        </select>
      </label>
      <label>Item
        <input list="items" value={item} onChange={(e) => setItem(e.target.value.trim().toUpperCase())} />
        <datalist id="items">{d.items.map((i) => <option key={i} value={i} />)}</datalist>
      </label>
      <label>As-of date
        <input type="date" value={date} min={d.min_as_of_date} max={d.max_as_of_date}
          onChange={(e) => setDate(e.target.value)} />
      </label>
    </>
  ) : <p className="note">{items.error ?? "Loading items…"}</p>;
  return { fields, store, item, date, ready: !!(d && d.items.includes(item) && date) };
}

export function Explorer() {
  const s = useSelection();
  const history = useApi<{ date: string; sales: number }[]>(s.ready ? `/history/${s.store}/${s.item}` : null);
  const fc = useApi<{ forecast: Day[] }>(
    s.ready ? "/forecast" : null,
    s.ready ? { item_id: s.item, store_id: s.store, as_of_date: s.date } : undefined,
  );
  const days = fc.data?.forecast;
  const ahead = new Map(days?.map((f) => [f.date, f]));
  const known = new Map(history.data?.map((h) => [h.date, h.sales]));
  const end = days?.[days.length - 1]?.date ?? "";
  const rows = [...new Set([...known.keys(), ...ahead.keys()])].sort().filter((d) => d <= end).slice(-84)
    .map((d) => {
      const f = ahead.get(d);
      return { date: d, actual: known.get(d), median: f?.q50, band: f ? [f.q10, f.q90] : undefined };
    });
  const total = days?.reduce((a, f) => a + f.mean, 0) ?? 0;
  return (
    <>
      <Header title="Forecast explorer" sub="28-day probabilistic forecast, using only sales up to the as-of date." />
      <Card><div className="form">{s.fields}</div></Card>
      {fc.error && <p className="error">{fc.error}</p>}
      {days && (
        <>
          <div className="grid">
            <Stat label="Expected demand, 28 days" value={total.toFixed(0)} hint="units" />
            <Stat label="Average per day" value={(total / 28).toFixed(1)} hint="units" />
            <Stat label="As of" value={s.date} />
          </div>
          <Card title="Daily units: history, actuals and forecast">
            <ResponsiveContainer width="100%" height={360}>
              <ComposedChart data={rows}>
                <CartesianGrid vertical={false} stroke="var(--line)" />
                <XAxis dataKey="date" minTickGap={40} /><YAxis />
                <Tooltip formatter={(v) => Array.isArray(v)
                  ? v.map((x) => Number(x).toFixed(1)).join(" – ") : Number(v).toFixed(1)} />
                <Legend />
                <Area dataKey="band" name="10th–90th percentile" fill="#2a78d6" fillOpacity={0.18} stroke="none"
                  isAnimationActive={false} />
                <Line dataKey="actual" name="Actual sales" stroke="#eb6834" dot={false} strokeWidth={2}
                  isAnimationActive={false} />
                <Line dataKey="median" name="Median forecast" stroke="#2a78d6" dot={false} strokeWidth={2}
                  isAnimationActive={false} />
              </ComposedChart>
            </ResponsiveContainer>
          </Card>
        </>
      )}
    </>
  );
}

type Order = {
  order_quantity: number; order_up_to_level: number; protection_days: number;
  expected_demand: number; service_level: number; note: string;
};

export function Reorder() {
  const s = useSelection();
  const [stock, setStock] = useState("10");
  const [onOrder, setOnOrder] = useState("0");
  const [out, setOut] = useState<{ data?: Order; error?: string; busy?: boolean }>({});
  useEffect(() => setOut({}), [s.item, s.store, s.date, stock, onOrder]);
  const submit = (e: FormEvent) => {
    e.preventDefault();
    setOut({ busy: true });
    call<Order>("/reorder", {
      item_id: s.item, store_id: s.store, as_of_date: s.date,
      current_stock: Number(stock), on_order: Number(onOrder),
    }).then((data) => setOut({ data })).catch((err: Error) => setOut({ error: err.message }));
  };
  const o = out.data;
  return (
    <>
      <Header title="Reorder tool" sub="How many units to order now, based on the model's 90th percentile of demand." />
      <Card>
        <form className="form" onSubmit={submit}>
          {s.fields}
          <label>Current stock
            <input type="number" min="0" required value={stock} onChange={(e) => setStock(e.target.value)} />
          </label>
          <label>Already on order
            <input type="number" min="0" required value={onOrder} onChange={(e) => setOnOrder(e.target.value)} />
          </label>
          <button disabled={!s.ready || out.busy}>{out.busy ? "Calculating…" : "Recommend order"}</button>
        </form>
      </Card>
      {out.error && <p className="error">{out.error}</p>}
      {o && (
        <>
          <div className="grid">
            <Stat label="Recommended order" value={String(o.order_quantity)} hint="units" />
            <Stat label="Order-up-to level" value={String(o.order_up_to_level)}
              hint={`${Math.round(o.service_level * 100)}th percentile`} />
          </div>
          <Card title="How this was calculated">
            <Table head={["Input", "Value"]} rows={[
              ["Protection period (lead time + review)", `${o.protection_days} days`],
              ["Expected demand in that period", o.expected_demand],
              ["Stock + on order", Number(stock) + Number(onOrder)],
            ]} />
            <p className="note">{o.note}</p>
          </Card>
        </>
      )}
    </>
  );
}
