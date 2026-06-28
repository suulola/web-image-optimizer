import { SectionContinue } from "@/components/configure/ConfigureSection";
import type { ImageRole } from "@/lib/api";
import { ROLE_OPTIONS, type ConfigureValues } from "@/lib/configure";

type RoleSectionProps = {
  continueLabel: string;
  values: ConfigureValues;
  onContinue: () => void;
  onRoleChange: (role: ImageRole) => void;
  onUpdateValues: (
    updater: (current: ConfigureValues) => ConfigureValues,
  ) => void;
};

export function RoleSection({
  continueLabel,
  values,
  onContinue,
  onRoleChange,
  onUpdateValues,
}: RoleSectionProps) {
  return (
    <>
      <fieldset className="configure-choice-grid">
        <legend className="sr-only">Image role</legend>
        {Object.entries(ROLE_OPTIONS).map(([role, option]) => (
          <label key={role} className="configure-choice-card">
            <input
              type="radio"
              name="image-role"
              checked={values.imageRole === role}
              onChange={() => onRoleChange(role as ImageRole)}
            />
            <span>
              <strong>{option.label}</strong>
              <span>{option.description}</span>
              <span className="configure-card-preview">{option.preview}</span>
            </span>
          </label>
        ))}
      </fieldset>
      {values.imageRole === "hero_lcp" ? (
        <label className="configure-checkbox-row">
          <input
            type="checkbox"
            checked={values.includePreload}
            onChange={(event) =>
              onUpdateValues((current) => ({
                ...current,
                includePreload: event.target.checked,
              }))
            }
          />
          <span>Include optional preload guidance</span>
        </label>
      ) : null}
      <SectionContinue label={continueLabel} onClick={onContinue} />
    </>
  );
}
