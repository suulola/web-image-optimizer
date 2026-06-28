import { useState } from "react";

import type { SourceAnalysis, SourceRecommendations } from "@/lib/api";
import {
  classificationLabel,
  hasTransparency,
  type ConfigureValues,
} from "@/lib/configure";
import { formatBytes, formatNumber } from "@/lib/format";
import { formatList } from "@/hooks/useConfigureForm";

export function SourceSummary({
  previewHref,
  source,
  recommendations,
  values,
  onChooseDifferent,
}: {
  previewHref: string;
  source: SourceAnalysis;
  recommendations: SourceRecommendations;
  values: ConfigureValues;
  onChooseDifferent: () => void;
}) {
  const [previewFailed, setPreviewFailed] = useState(false);
  return (
    <section className="source-panel">
      <div className="source-preview-frame">
        {previewFailed ? (
          <span className="source-preview-placeholder">
            Preview unavailable
          </span>
        ) : (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={previewHref}
            alt=""
            onError={() => setPreviewFailed(true)}
          />
        )}
      </div>
      <div className="source-panel-body">
        <h2>{source.display_filename || "Uploaded image"}</h2>
        <dl>
          <SourceFact
            label="Format"
            value={source.source_format || "Unknown"}
          />
          <SourceFact
            label="Size"
            value={
              source.size_bytes ? formatBytes(source.size_bytes) : "Unknown"
            }
          />
          <SourceFact
            label="Dimensions"
            value={`${formatNumber(source.source_width || 0)} × ${formatNumber(
              source.source_height || 0,
            )}`}
          />
          <SourceFact
            label="Aspect ratio"
            value={(source.aspect_ratio || 0).toFixed(2)}
          />
          <SourceFact
            label="Transparency"
            value={hasTransparency(source) ? "Detected" : "Not detected"}
          />
          <SourceFact
            label="Classification"
            value={classificationLabel(recommendations)}
          />
        </dl>
        <p>
          Current plan: {values.formats.length} formats · {values.widths.length}{" "}
          widths
        </p>
        <button type="button" onClick={onChooseDifferent}>
          Choose a different image
        </button>
      </div>
    </section>
  );
}

export function SourceFact({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt>{label}</dt>
      <dd>{value}</dd>
    </div>
  );
}

export function LiveSummary({
  values,
  source,
  issues,
  variantCount,
}: {
  values: ConfigureValues;
  source: SourceAnalysis;
  issues: Array<{ severity: "error" | "warning" | "info" }>;
  variantCount: number;
}) {
  const warningCount = issues.filter(
    (issue) => issue.severity === "warning",
  ).length;
  const errorCount = issues.filter(
    (issue) => issue.severity === "error",
  ).length;

  return (
    <section className="live-summary-panel">
      <h2>Output summary</h2>
      <dl>
        <SourceFact label="Formats" value={formatList(values.formats)} />
        <SourceFact
          label="Widths"
          value={values.widths.map((width) => `${width}px`).join(", ")}
        />
        <SourceFact label="Generated assets" value={String(variantCount)} />
        <SourceFact
          label="Transparency"
          value={
            hasTransparency(source) && values.formats.includes("jpeg")
              ? `JPEG flattened on ${values.jpegBackground}`
              : "Preserved where supported"
          }
        />
      </dl>
      <p>
        {errorCount ? `${errorCount} blocking issue` : "No blocking issues"} ·{" "}
        {warningCount} warnings
      </p>
    </section>
  );
}
