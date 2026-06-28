import { SectionContinue } from "@/components/configure/ConfigureSection";
import type { ConfigureValues } from "@/lib/configure";

type CodePreferencesSectionProps = {
  continueLabel: string;
  values: ConfigureValues;
  onContinue: () => void;
  onSizesChange: (sizes: string) => void;
  onUpdateValues: (
    updater: (current: ConfigureValues) => ConfigureValues,
  ) => void;
};

export function CodePreferencesSection({
  continueLabel,
  values,
  onContinue,
  onSizesChange,
  onUpdateValues,
}: CodePreferencesSectionProps) {
  return (
    <>
      <div className="code-preference-grid">
        <label>
          <span>`sizes` starting point</span>
          <input
            value={values.sizes}
            onChange={(event) => onSizesChange(event.target.value)}
          />
          <small>Match this expression to the rendered layout.</small>
        </label>
        <label>
          <span>Asset path prefix</span>
          <input
            value={values.assetPath}
            onChange={(event) =>
              onUpdateValues((current) => ({
                ...current,
                assetPath: event.target.value,
              }))
            }
          />
        </label>
        <label>
          <span>Alt text</span>
          <input
            value={values.altText}
            disabled={values.decorative}
            onChange={(event) =>
              onUpdateValues((current) => ({
                ...current,
                altText: event.target.value,
              }))
            }
          />
          <small>Leave empty only when the final image is decorative.</small>
        </label>
        <label className="configure-checkbox-row">
          <input
            type="checkbox"
            checked={values.decorative}
            onChange={(event) =>
              onUpdateValues((current) => ({
                ...current,
                decorative: event.target.checked,
                altText: event.target.checked ? "" : current.altText,
              }))
            }
          />
          <span>This image is decorative</span>
        </label>
      </div>
      <SectionContinue label={continueLabel} onClick={onContinue} />
    </>
  );
}
