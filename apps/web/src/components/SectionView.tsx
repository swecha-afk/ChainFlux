import type { Section } from "../sections";
import { HealthPanel } from "./HealthPanel";
import { EngineViews } from "./EngineViews";

export function SectionView({ section }: { section: Section }) {
  if (section.id !== "command-center") {
    return (
      <div className="mx-auto grid max-w-6xl gap-6 xl:grid-cols-[minmax(0,1.4fr)_minmax(18rem,0.8fr)]">
        <EngineViews sectionId={section.id} />
        <PendingScope section={section} />
      </div>
    );
  }
  return (
    <div className="mx-auto grid max-w-6xl gap-6 xl:grid-cols-[minmax(0,1.4fr)_minmax(18rem,0.8fr)]">
      <article className="border border-line bg-navy-900">
        <div className="border-b border-line px-5 py-4">
          <p className="font-mono text-[11px] tracking-[0.14em] text-cyan uppercase">Implementation status</p>
          <p className="mt-2 text-sm text-warning">{section.status}</p>
        </div>
        <div className="px-5 py-5">
          <h2 className="text-lg font-medium text-ink">{section.title}</h2>
          <p className="mt-3 max-w-3xl text-sm leading-7 text-muted">{section.purpose}</p>
        </div>
      </article>
      {section.id === "command-center" ? <HealthPanel /> : <PendingScope section={section} />}
    </div>
  );
}

function PendingScope({ section }: { section: Section }) {
  return (
    <aside className="border border-line bg-navy-950 px-5 py-4">
      <h2 className="text-sm font-medium text-ink">Data source</h2>
      <ul className="mt-3 space-y-2 text-sm leading-6 text-muted">
        <li>All values are read from the ChainFlux backend.</li>
        <li>{section.title} does not execute real procurement actions.</li>
        <li>Loading and error states are handled explicitly.</li>
      </ul>
    </aside>
  );
}
