import { LOSSY_FORMATS } from "@/components/configure/constants";
import { SectionContinue } from "@/components/configure/ConfigureSection";
import {
  FORMAT_DETAILS,
  QUALITY_PRESETS,
  type ConfigureValues,
  type QualityPreset,
} from "@/lib/configure";

type QualitySectionProps = {
  continueLabel: string;
  values: ConfigureValues;
  onContinue: () => void;
  onPresetChange: (preset: QualityPreset) => void;
  onUpdateValues: (
    updater: (current: ConfigureValues) => ConfigureValues,
  ) => void;
};

export function QualitySection({
  continueLabel,
  values,
  onContinue,
  onPresetChange,
  onUpdateValues,
}: QualitySectionProps) {
  return (
    <>
      <fieldset className="configure-choice-grid">
        <legend className="sr-only">Quality preset</legend>
        {Object.entries(QUALITY_PRESETS).map(([preset, presetValue]) => (
          <label key={preset} className="configure-choice-card">
            <input
              type="radio"
              name="quality-preset"
              checked={values.qualityPreset === preset}
              onChange={() => onPresetChange(preset as QualityPreset)}
            />
            <span>
              <strong>{presetValue.label}</strong>
              <span>
                AVIF {presetValue.quality.avif} · WebP{" "}
                {presetValue.quality.webp} · JPEG {presetValue.quality.jpeg}
              </span>
            </span>
          </label>
        ))}
      </fieldset>

      <details className="advanced-quality">
        <summary>Advanced quality values</summary>
        <div className="quality-input-grid">
          {LOSSY_FORMATS.filter((format) =>
            values.formats.includes(format),
          ).map((format) => (
            <label key={format}>
              <span>{FORMAT_DETAILS[format].label}</span>
              <input
                type="number"
                min={1}
                max={100}
                value={values.quality[format]}
                onChange={(event) =>
                  onUpdateValues((current) => ({
                    ...current,
                    quality: {
                      ...current.quality,
                      [format]: Number(event.target.value),
                    },
                  }))
                }
              />
            </label>
          ))}
          {values.formats.includes("png") ? (
            <p>PNG: Optimized lossless compression.</p>
          ) : null}
        </div>
      </details>
      <p className="configure-hint">
        Quality values are not equivalent across formats. Unnecessary metadata,
        including EXIF metadata, will be removed. Orientation is applied first.
      </p>

      <SectionContinue label={continueLabel} onClick={onContinue} />
    </>
  );
}
