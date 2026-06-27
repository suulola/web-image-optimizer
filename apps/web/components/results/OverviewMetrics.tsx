import type { PublicManifest } from "@/lib/api";
import { resultMetrics } from "@/lib/results";

export function OverviewMetrics({ manifest }: { manifest: PublicManifest }) {
  return (
    <section
      className="results-panel results-metrics"
      aria-labelledby="overview-title"
    >
      <h2 id="overview-title">Output overview</h2>
      <dl className="results-metric-grid">
        {resultMetrics(manifest).map((metric) => (
          <div key={metric.label} className="results-metric">
            <dt>{metric.label}</dt>
            <dd>{metric.value}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
