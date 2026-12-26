import { useEffect, useState } from "react";
import { fetchApi } from "../api/client";
import type { SectionId } from "../sections";

interface Summary {
  products: number;
  suppliers: number;
  warehouses: number;
  customer_orders: number;
  purchase_orders: number;
  inventory_records: number;
  shipments: number;
  supplier_performance: number;
}

export function EngineViews({ sectionId }: { sectionId: SectionId }) {
  if (sectionId === "command-center") return null;
  if (sectionId === "demand-intelligence") return <DemandView />;
  if (sectionId === "inventory-intelligence") return <InventoryView />;
  return <DataView />;
}

function DataView() {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    fetchApi<Summary>("/api/v1/data/summary").then(setSummary).catch((e) => setError(e.message));
  }, []);
  if (error) return <StateCard title="Data unavailable" text={error} />;
  if (!summary) return <StateCard title="Loading NovaMart data" text="Reading database-backed records." />;
  const items: Array<[string, number]> = [
    ["Products", summary.products],
    ["Suppliers", summary.suppliers],
    ["Warehouses", summary.warehouses],
    ["Customer orders", summary.customer_orders],
    ["Purchase orders", summary.purchase_orders],
    ["Inventory records", summary.inventory_records],
  ];
  return (
    <section className="border border-line bg-navy-900">
      <Header title="NovaMart Data Foundation" />
      <MetricGrid items={items} />
    </section>
  );
}

function DemandView() {
  const [overview, setOverview] = useState<{ forecast_coverage: number; latest_run_status: string; latest_horizon_days: number | null } | null>(null);
  const [results, setResults] = useState<Array<{ forecast_date: string; predicted_demand: number; model_name: string }>[]>([]);
  const [error, setError] = useState("");
  useEffect(() => {
    fetchApi<typeof overview>("/api/v1/forecasting/overview").then(setOverview).catch((e) => setError(e.message));
  }, []);
  const run = async () => {
    setError("");
    try {
      await fetchApi("/api/v1/forecasting/run", { method: "POST" });
      const [nextOverview, nextResults] = await Promise.all([
        fetchApi<typeof overview>("/api/v1/forecasting/overview"),
        fetchApi<{ items: Array<{ forecast_date: string; predicted_demand: number; model_name: string }> }>("/api/v1/forecasting/results?page_size=30"),
      ]);
      setOverview(nextOverview);
      setResults([nextResults.items]);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Forecast run failed");
    }
  };
  if (error) return <StateCard title="Forecast unavailable" text={error} />;
  return (
    <section className="border border-line bg-navy-900">
      <Header title="Demand Forecasting" />
      <div className="px-5 py-5">
        <button type="button" onClick={run} className="rounded border border-accent px-3 py-2 text-sm text-cyan">Run 30-day forecast</button>
        <div className="mt-5 grid grid-cols-2 gap-3">
          <Metric label="Forecast coverage" value={overview?.forecast_coverage ?? "—"} />
          <Metric label="Latest status" value={overview?.latest_run_status ?? "—"} />
        </div>
        {results.length > 0 ? (
          <div className="mt-5 max-h-64 overflow-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-muted"><tr><th className="py-2">Date</th><th>Demand</th><th>Model</th></tr></thead>
              <tbody>{results[0].map((row, i) => <tr key={i} className="border-t border-line"><td className="py-2">{row.forecast_date}</td><td>{row.predicted_demand.toFixed(2)}</td><td>{row.model_name}</td></tr>)}</tbody>
            </table>
          </div>
        ) : null}
      </div>
    </section>
  );
}

function InventoryView() {
  const [overview, setOverview] = useState<{ total_inventory_value: number; total_skus: number; risk_distribution: Record<string, number> } | null>(null);
  const [recommendations, setRecommendations] = useState<Array<{ id: string; suggested_quantity: number; status: string }>[]>([]);
  const [error, setError] = useState("");
  useEffect(() => {
    fetchApi<typeof overview>("/api/v1/inventory/overview").then(setOverview).catch((e) => setError(e.message));
  }, []);
  const run = async () => {
    try {
      await fetchApi("/api/v1/inventory/replenishment/run", { method: "POST" });
      const next = await fetchApi<{ items: Array<{ id: string; suggested_quantity: number; status: string }> }>("/api/v1/inventory/recommendations?page_size=25");
      setRecommendations([next.items]);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Replenishment run failed");
    }
  };
  if (error) return <StateCard title="Inventory unavailable" text={error} />;
  return (
    <section className="border border-line bg-navy-900">
      <Header title="Inventory Intelligence" />
      <div className="px-5 py-5">
        <button type="button" onClick={run} className="rounded border border-accent px-3 py-2 text-sm text-cyan">Generate recommendations</button>
        <div className="mt-5 grid grid-cols-2 gap-3">
          <Metric label="Inventory SKUs" value={overview?.total_skus ?? "—"} />
          <Metric label="Inventory value" value={overview ? overview.total_inventory_value.toLocaleString("en-IN") : "—"} />
        </div>
        {recommendations.length > 0 ? (
          <div className="mt-5 space-y-2">{recommendations[0].map((row) => <div key={row.id} className="flex justify-between border-t border-line py-2 text-sm"><span>Suggested quantity</span><b>{row.suggested_quantity}</b></div>)}</div>
        ) : null}
      </div>
    </section>
  );
}

function Header({ title }: { title: string }) {
  return <div className="border-b border-line px-5 py-4"><p className="font-mono text-[11px] tracking-[0.14em] text-cyan uppercase">Database-backed module</p><h2 className="mt-2 text-lg font-medium">{title}</h2></div>;
}

function MetricGrid({ items }: { items: Array<[string, number]> }) {
  return <div className="grid grid-cols-2 gap-3 p-5 md:grid-cols-3">{items.map(([label, value]) => <Metric key={label} label={label} value={value} />)}</div>;
}

function Metric({ label, value }: { label: string; value: string | number }) {
  return <div className="border border-line bg-navy-950 p-4"><p className="text-xs text-muted">{label}</p><p className="mt-2 text-xl text-ink">{value}</p></div>;
}

function StateCard({ title, text }: { title: string; text: string }) {
  return <section className="border border-line bg-navy-900 px-5 py-5"><h2 className="text-lg">{title}</h2><p className="mt-2 text-sm text-muted">{text}</p></section>;
}
