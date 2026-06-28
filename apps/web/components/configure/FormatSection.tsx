import { FORMAT_ORDER } from "@/components/configure/constants";
import { SectionContinue } from "@/components/configure/ConfigureSection";
import type {
  OutputFormat,
  SourceAnalysis,
  SourceRecommendations,
} from "@/lib/api";
import {
  FORMAT_DETAILS,
  hasTransparency,
  type ConfigureValues,
} from "@/lib/configure";

type FormatSectionProps = {
  continueLabel: string;
  recommendations: SourceRecommendations;
  source: SourceAnalysis;
  values: ConfigureValues;
  onContinue: () => void;
  onToggleFormat: (format: OutputFormat) => void;
  onUpdateValues: (
    updater: (current: ConfigureValues) => ConfigureValues,
  ) => void;
};

export function FormatSection({
  continueLabel,
  recommendations,
  source,
  values,
  onContinue,
  onToggleFormat,
  onUpdateValues,
}: FormatSectionProps) {
  return (
    <>
      <div className="format-card-grid">
        {FORMAT_ORDER.map((format) => {
          const detail = FORMAT_DETAILS[format];
          const selected = values.formats.includes(format);
          const recommended = recommendations.formats?.includes(format);
          return (
            <label
              key={format}
              className={[
                "format-card",
                selected ? "format-card-selected" : "",
              ].join(" ")}
            >
              <input
                type="checkbox"
                checked={selected}
                onChange={() => onToggleFormat(format)}
              />
              <span>
                <span className="format-card-title">
                  {detail.label}
                  {recommended ? (
                    <span className="configure-badge">Recommended</span>
                  ) : null}
                </span>
                <span>{detail.use}</span>
                <span>{detail.tradeoff}</span>
                <span className="format-card-meta">{detail.transparency}</span>
              </span>
            </label>
          );
        })}
      </div>

      {hasTransparency(source) && values.formats.includes("jpeg") ? (
        <div className="configure-warning-block">
          <p className="font-semibold">JPEG does not support transparency.</p>
          <p>
            Choose the opaque background used when transparent pixels are
            flattened for JPEG.
          </p>
          <div className="jpeg-color-row">
            <input
              type="color"
              value={values.jpegBackground}
              aria-label="JPEG background color picker"
              onChange={(event) =>
                onUpdateValues((current) => ({
                  ...current,
                  jpegBackground: event.target.value,
                  jpegBackgroundConfirmed: false,
                }))
              }
            />
            <label>
              <span>Background color</span>
              <input
                value={values.jpegBackground}
                onChange={(event) =>
                  onUpdateValues((current) => ({
                    ...current,
                    jpegBackground: event.target.value,
                    jpegBackgroundConfirmed: false,
                  }))
                }
              />
            </label>
          </div>
          <label className="configure-checkbox-row">
            <input
              type="checkbox"
              checked={values.jpegBackgroundConfirmed}
              onChange={(event) =>
                onUpdateValues((current) => ({
                  ...current,
                  jpegBackgroundConfirmed: event.target.checked,
                }))
              }
            />
            <span>Use this background for JPEG</span>
          </label>
        </div>
      ) : null}

      <SectionContinue label={continueLabel} onClick={onContinue} />
    </>
  );
}
