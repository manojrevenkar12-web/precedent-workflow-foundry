import { useState } from "react";
import type { Results } from "./shared/data";
import { useJson } from "./shared/data";
import { EmptyState, ErrorState, Section, Skeleton } from "./shared/ui";
import { Firms } from "./features/firms/Firms";
import { Designs } from "./features/designs/Designs";
import { Access } from "./features/access/Access";
import { Components } from "./features/components/Components";
import { Claims } from "./features/claims/Claims";
import "./app.css";

const VIEWS = ["Firms", "Designs", "Access", "Components", "Claims"] as const;
type View = (typeof VIEWS)[number];

function Body({ view, data }: { view: View; data: Results }) {
  const r = data.results;
  const split = data.split === "heldout" ? "held-out" : "dev";
  if (view === "Firms")
    return (
      <Section title="Four firms in the first year" lede="Each firm keeps its documents under its own field names and language. Bespoke builds each firm from scratch; copy-paste reuses the first firm's workflows; the foundry learns each firm's adapter from KM labels. Open a firm for what the adapter learned.">
        <Firms data={data} />
      </Section>
    );
  if (view === "Designs")
    return (
      <Section title="Seven ways to run the same years" lede={`${r.years} ${split} years, ${r.firms_per_year} firms a year, the same firms, questions and model releases for every design.`}>
        <Designs data={data} />
      </Section>
    );
  if (view === "Access")
    return (
      <Section title="Search as the asker" lede="The same workflows, wired with the asker's identity or with a service account.">
        <Access data={data} />
      </Section>
    );
  if (view === "Components")
    return (
      <Section title="The components, measured" lede={`Adapters, retrieval choice and the curation agent, scored on ${r.components.firms} simulated firms against the planted truth.`}>
        <Components data={data} />
      </Section>
    );
  return (
    <Section title="Claims written before the held-out years ran" lede="Locked by hash in results/heldout.lock before the held-out run.">
      <Claims data={data} />
    </Section>
  );
}

export function App() {
  const load = useJson<Results>("./data/results.json", (d) => !d.results || Object.keys(d.results.strategies ?? {}).length === 0);
  const [view, setView] = useState<View>("Firms");
  return (
    <div className="app">
      <header className="masthead">
        <h1>Precedent workflow foundry</h1>
        <p>Customer AI workflows on a law firm's own knowledge: built once as templates, fitted to each firm by a learned adapter, run as the person who asks.</p>
        <nav aria-label="Views">{VIEWS.map((v) => <button key={v} aria-pressed={v === view} onClick={() => setView(v)}>{v}</button>)}</nav>
      </header>
      <main>
        {load.state === "loading" && <Skeleton label="Loading the study results" />}
        {load.state === "error" && <ErrorState message={load.message} onRetry={load.retry} />}
        {load.state === "empty" && <EmptyState title="No results yet">Run <code>pwf dev</code> and <code>pwf export</code> to write <code>public/data/results.json</code>.</EmptyState>}
        {load.state === "ready" && <Body view={view} data={load.data} />}
      </main>
    </div>
  );
}
