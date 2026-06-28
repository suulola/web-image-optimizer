import { SectionContinue } from "@/components/configure/ConfigureSection";
import type {
  AppConfig,
  SourceAnalysis,
  SourceRecommendations,
} from "@/lib/api";
import { calculateHeight, type ConfigureValues } from "@/lib/configure";
import { formatNumber } from "@/lib/format";

type WidthSectionProps = {
  config: AppConfig;
  continueLabel: string;
  customWidth: string;
  customWidthError: string;
  selectedVariantCount: number;
  source: SourceAnalysis;
  recommendations: SourceRecommendations;
  values: ConfigureValues;
  onContinue: () => void;
  onCustomWidthChange: (value: string) => void;
  onRequestCustomWidth: () => void;
  onToggleWidth: (width: number) => void;
};

export function WidthSection({
  config,
  continueLabel,
  customWidth,
  customWidthError,
  selectedVariantCount,
  source,
  recommendations,
  values,
  onContinue,
  onCustomWidthChange,
  onRequestCustomWidth,
  onToggleWidth,
}: WidthSectionProps) {
  return (
    <>
      <div className="width-toggle-grid">
        {config.width_presets
          .filter((width) => width <= (source.source_width || 0))
          .map((width) => (
            <WidthToggle
              key={width}
              width={width}
              selected={values.widths.includes(width)}
              recommended={recommendations.widths?.includes(width)}
              onToggle={() => onToggleWidth(width)}
            />
          ))}
        {source.source_width ? (
          <WidthToggle
            width={source.source_width}
            selected={values.widths.includes(source.source_width)}
            recommended={recommendations.widths?.includes(source.source_width)}
            sourceWidth
            onToggle={() => onToggleWidth(source.source_width || 0)}
          />
        ) : null}
      </div>

      <div className="custom-width-row">
        <label>
          <span>Add a custom width</span>
          <input
            inputMode="numeric"
            value={customWidth}
            onChange={(event) => onCustomWidthChange(event.target.value)}
            placeholder="960"
          />
        </label>
        <button
          type="button"
          className="button-secondary px-4 py-2 text-sm"
          onClick={onRequestCustomWidth}
        >
          Add width
        </button>
      </div>
      {customWidthError ? (
        <p className="configure-field-error">{customWidthError}</p>
      ) : null}

      <div className="selected-width-list">
        {values.widths.map((width) => (
          <button
            key={width}
            type="button"
            className="selected-width-chip"
            onClick={() => onToggleWidth(width)}
          >
            <span>
              {formatNumber(width)} ×{" "}
              {formatNumber(calculateHeight(source, width))}
            </span>
            {width > (source.source_width || 0) ? (
              <span className="configure-badge-warning">Upscaled</span>
            ) : null}
            <span aria-hidden="true">×</span>
          </button>
        ))}
      </div>

      <p className="configure-hint">
        {values.formats.length} formats × {values.widths.length} widths ={" "}
        {selectedVariantCount} assets. Active limits:{" "}
        {config.limits.max_output_widths} unique widths and{" "}
        {config.limits.max_variants} variants.
      </p>

      <SectionContinue label={continueLabel} onClick={onContinue} />
    </>
  );
}

function WidthToggle({
  width,
  selected,
  recommended,
  sourceWidth,
  onToggle,
}: {
  width: number;
  selected: boolean;
  recommended?: boolean;
  sourceWidth?: boolean;
  onToggle: () => void;
}) {
  return (
    <label
      className={["width-toggle", selected ? "width-toggle-selected" : ""].join(
        " ",
      )}
    >
      <input type="checkbox" checked={selected} onChange={onToggle} />
      <span>{formatNumber(width)} px</span>
      {sourceWidth ? <small>Source width</small> : null}
      {recommended ? <small>Recommended</small> : null}
    </label>
  );
}
