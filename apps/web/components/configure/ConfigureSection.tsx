import { forwardRef, type ReactNode } from "react";

import type { SectionKey, ValidationIssue } from "@/lib/configure";

type ConfigureSectionProps = {
  available: boolean;
  children: ReactNode;
  expanded: boolean;
  index: number;
  issues: ValidationIssue[];
  onToggle: (open: boolean) => void;
  purpose: string;
  section: SectionKey;
  state: string;
  summary: string;
  title: string;
};

export const ConfigureSection = forwardRef<HTMLElement, ConfigureSectionProps>(
  function ConfigureSection(
    {
      available,
      children,
      expanded,
      index,
      issues,
      onToggle,
      purpose,
      section,
      state,
      summary,
      title,
    },
    ref,
  ) {
    const headingId = `section-${section}`;
    return (
      <section
        ref={ref}
        id={section}
        className={[
          "configure-section",
          !available ? "configure-section-locked" : "",
        ].join(" ")}
        tabIndex={-1}
        aria-labelledby={headingId}
      >
        <button
          type="button"
          className="configure-section-header"
          disabled={!available}
          aria-expanded={expanded}
          aria-controls={`${section}-content`}
          onClick={() => onToggle(!expanded)}
        >
          <span className="configure-section-number">
            {String(index).padStart(2, "0")}
          </span>
          <span>
            <span id={headingId} className="configure-section-title">
              {title}
            </span>
            <span className="configure-section-purpose">{purpose}</span>
            <span className="configure-section-summary">{summary}</span>
          </span>
          <span className={`configure-section-state configure-state-${state}`}>
            {state}
          </span>
        </button>

        {expanded && available ? (
          <div id={`${section}-content`} className="configure-section-content">
            {issues.length ? <InlineIssues issues={issues} /> : null}
            {children}
          </div>
        ) : null}
      </section>
    );
  },
);

function InlineIssues({ issues }: { issues: ValidationIssue[] }) {
  return (
    <div className="inline-issue-list">
      {issues.map((issue, index) => (
        <p key={`${issue.section}-${issue.message}-${index}`}>
          <span>{issue.severity}</span> {issue.message}
        </p>
      ))}
    </div>
  );
}

export function ErrorSummary({
  issues,
  summaryRef,
}: {
  issues: ValidationIssue[];
  summaryRef: React.RefObject<HTMLDivElement | null>;
}) {
  return (
    <div
      ref={summaryRef}
      className="configure-error-summary"
      tabIndex={-1}
      role="alert"
    >
      <h2>Fix these before conversion</h2>
      <ul>
        {issues.map((issue, index) => (
          <li key={`${issue.section}-${index}`}>
            <a href={`#${issue.section}`}>{issue.message}</a>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function SectionContinue({
  label,
  onClick,
}: {
  label: string;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      className="button-secondary configure-continue"
      onClick={onClick}
    >
      {label}
    </button>
  );
}
