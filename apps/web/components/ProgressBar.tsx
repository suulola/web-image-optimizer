type ProgressBarProps = {
  label: string;
  percent: number | null;
};

export function ProgressBar({ label, percent }: ProgressBarProps) {
  const isDeterminate = typeof percent === "number";

  return (
    <div className="space-y-2" aria-live="polite">
      <div className="progress-copy flex items-center justify-between gap-4 text-sm">
        <span>{label}</span>
        {isDeterminate ? (
          <span className="tabular-nums">{percent}%</span>
        ) : null}
      </div>
      <div
        className="progress-track"
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={isDeterminate ? percent : undefined}
      >
        <div
          className={
            isDeterminate
              ? "progress-fill progress-fill-determinate"
              : "progress-fill progress-fill-indeterminate"
          }
          style={isDeterminate ? { width: `${percent}%` } : undefined}
        />
      </div>
    </div>
  );
}
