import { useEffect, useState } from "react";
import { useApi, type Results } from "./api";
import { Accuracy, Explain, Inventory, Overview } from "./pages/Reports";
import { Explorer, Reorder } from "./pages/Tools";

const PAGES = ["Overview", "Forecast", "Reorder", "Accuracy", "Inventory", "Explainability"] as const;
type Page = (typeof PAGES)[number];
const fromHash = (): Page => PAGES.find((p) => "#" + p.toLowerCase() === location.hash) ?? "Overview";

export default function App() {
  const [page, setPage] = useState<Page>(fromHash);
  useEffect(() => {
    const on = () => setPage(fromHash());
    addEventListener("hashchange", on);
    return () => removeEventListener("hashchange", on);
  }, []);
  const results = useApi<Results>("/results");
  const health = useApi<{ model_version: string }>("/health");
  const r = results.data;
  const needsResults = page !== "Forecast" && page !== "Reorder";

  return (
    <div className="shell">
      <aside>
        <div className="brand">
          <span className="logo">▲</span>
          <div>Demand Engine<small>Walmart M5 · California FOODS</small></div>
        </div>
        <nav>
          {PAGES.map((p) => (
            <a key={p} href={"#" + p.toLowerCase()} className={p === page ? "on" : ""}>{p}</a>
          ))}
        </nav>
        <div className={"status " + (health.data ? "ok" : "")}>
          {health.data ? `API online · model ${health.data.model_version}` : "API offline"}
        </div>
      </aside>
      <main>
        {needsResults && !r && <p className="note">{results.error ?? "Loading results…"}</p>}
        {page === "Overview" && r && <Overview r={r} />}
        {page === "Forecast" && <Explorer />}
        {page === "Reorder" && <Reorder />}
        {page === "Accuracy" && r && <Accuracy r={r} />}
        {page === "Inventory" && r && <Inventory r={r} />}
        {page === "Explainability" && r && <Explain r={r} />}
      </main>
    </div>
  );
}
