import type { PublicManifest } from "@/lib/api";
import { resultWarnings } from "@/lib/results";

export function WarningsPanel({ manifest }: { manifest: PublicManifest }) {
  const warnings = resultWarnings(manifest);
  if (!warnings.length) {
    return null;
  }

  return (
    <section className="results-warning-panel" aria-labelledby="warnings-title">
      <h2 id="warnings-title">Review before publishing</h2>
      <ul>
        {warnings.map((warning) => (
          <li key={warning}>{warning}</li>
        ))}
      </ul>
    </section>
  );
}
