import { LOSSY_FORMATS } from "@/components/configure/constants";
import type { SourceAnalysis, SourceRecommendations } from "@/lib/api";
import {
  classificationLabel,
  FORMAT_DETAILS,
  hasTransparency,
  QUALITY_PRESETS,
  ROLE_OPTIONS,
  type ConfigureValues,
  type ValidationIssue,
} from "@/lib/configure";
import { formatNumber } from "@/lib/format";
import { formatList } from "@/hooks/useConfigureForm";

type ReviewSectionProps = {
  isSubmitting: boolean;
  issues: ValidationIssue[];
  recommendations: SourceRecommendations;
  source: SourceAnalysis;
  upscaledWidths: number[];
  values: ConfigureValues;
  variantCount: number;
  onChooseDifferent: () => void;
  onConvert: () => void;
  onEditSection: () => void;
  onReset: () => void;
};

export function ReviewSection({
  isSubmitting,
  issues,
  recommendations,
  source,
  upscaledWidths,
  values,
  variantCount,
  onChooseDifferent,
  onConvert,
  onEditSection,
  onReset,
}: ReviewSectionProps) {
  const visibleIssues = issues.filter((issue) => issue.severity !== "info");
  return (
    <>
      <div className="review-summary-grid">
        <ReviewItem
          label="Source"
          value={`${source.display_filename || "Image"} · ${formatNumber(
            source.source_width || 0,
          )} × ${formatNumber(source.source_height || 0)}`}
        />
        <ReviewItem label="Formats" value={formatList(values.formats)} />
        <ReviewItem
          label="Widths"
          value={values.widths.map((width) => `${width}px`).join(", ")}
        />
        <ReviewItem label="Generated assets" value={String(variantCount)} />
        <ReviewItem
          label="Quality"
          value={`${QUALITY_PRESETS[values.qualityPreset].label} · ${qualitySummary(
            values,
          )}`}
        />
        <ReviewItem
          label="Transparency"
          value={
            hasTransparency(source) && values.formats.includes("jpeg")
              ? `JPEG flattened on ${values.jpegBackground}`
              : "Preserved where supported"
          }
        />
        <ReviewItem
          label="Upscaling"
          value={
            upscaledWidths.length
              ? upscaledWidths.map((width) => `${width}px`).join(", ")
              : "None"
          }
        />
        <ReviewItem
          label="Role"
          value={`${ROLE_OPTIONS[values.imageRole].label} · ${
            ROLE_OPTIONS[values.imageRole].preview
          }`}
        />
        <ReviewItem label="sizes" value={values.sizes} />
        <ReviewItem
          label="Code targets"
          value={values.codeTargets.join(", ")}
        />
        <ReviewItem
          label="Retention"
          value="Generated files are private and retained for 24 hours."
        />
        <ReviewItem
          label="Classification"
          value={classificationLabel(recommendations)}
        />
        {visibleIssues.length ? (
          <div className="review-warning-list">
            <h3>Warnings and required checks</h3>
            {visibleIssues.map((issue, index) => (
              <p key={`${issue.message}-${index}`}>
                <span>{issue.severity}</span> {issue.message}
              </p>
            ))}
          </div>
        ) : null}
      </div>
      <div className="review-actions">
        <button
          type="button"
          className="button-primary px-6 py-3 text-sm"
          disabled={isSubmitting}
          onClick={onConvert}
        >
          {isSubmitting ? "Starting conversion..." : "Convert image"}
        </button>
        <button
          type="button"
          className="button-secondary px-4 py-2 text-sm"
          onClick={onEditSection}
        >
          Edit a section
        </button>
        <button
          type="button"
          className="button-secondary px-4 py-2 text-sm"
          onClick={onReset}
        >
          Reset to recommendations
        </button>
        <button
          type="button"
          className="button-secondary px-4 py-2 text-sm"
          onClick={onChooseDifferent}
        >
          Choose a different image
        </button>
      </div>
    </>
  );
}

function ReviewItem({ label, value }: { label: string; value: string }) {
  return (
    <div className="review-item">
      <dt>{label}</dt>
      <dd>{value}</dd>
    </div>
  );
}

function qualitySummary(values: ConfigureValues): string {
  return LOSSY_FORMATS.filter((format) => values.formats.includes(format))
    .map(
      (format) => `${FORMAT_DETAILS[format].label} ${values.quality[format]}`,
    )
    .join(" · ");
}
