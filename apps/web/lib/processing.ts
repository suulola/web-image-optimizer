import {
  API_BASE_URL,
  ApiError,
  type ConversionSummary,
  type JobStatus,
  type SourceAnalysis,
} from "@/lib/api";

export type ProcessState = JobStatus & {
  state: "queued" | "processing" | "packaging";
};

export type StageView = {
  label: string;
  description: string;
};

export const STAGE_VIEW: Record<ProcessState["state"], StageView> = {
  queued: {
    label: "Waiting for a worker",
    description: "Your job is in the queue.",
  },
  processing: {
    label: "Generating image variants",
    description: "Creating image assets.",
  },
  packaging: {
    label: "Packaging files",
    description: "Building your downloadable package...",
  },
};

const TERMINAL_STATES = new Set<JobStatus["state"]>([
  "completed",
  "failed",
  "cancelled",
  "expired",
]);

const ACTIVE_PROCESSING_STATES = new Set<JobStatus["state"]>([
  "queued",
  "processing",
  "packaging",
]);

export function isProcessState(
  status: JobStatus | undefined,
): status is ProcessState {
  return Boolean(
    status &&
    (status.state === "queued" ||
      status.state === "processing" ||
      status.state === "packaging"),
  );
}

export function isTerminalStatus(status: JobStatus | undefined): boolean {
  return Boolean(status && TERMINAL_STATES.has(status.state));
}

export function isActiveProcessingStatus(
  status: JobStatus | undefined,
): boolean {
  return Boolean(status && ACTIVE_PROCESSING_STATES.has(status.state));
}

export function stageDescription(status: ProcessState): string {
  const progress = status.progress;
  if (
    status.state === "processing" &&
    typeof progress?.completed_units === "number" &&
    typeof progress.total_units === "number"
  ) {
    return `Creating ${progress.completed_units}/${progress.total_units} assets...`;
  }
  return STAGE_VIEW[status.state].description;
}

export function progressLabel(status: ProcessState | null): string {
  if (!status) {
    return "Checking processing progress";
  }
  const progress = status.progress;
  if (
    typeof progress?.completed_units === "number" &&
    typeof progress.total_units === "number"
  ) {
    return `${progress.completed_units} of ${progress.total_units} assets generated`;
  }
  return STAGE_VIEW[status.state].description;
}

export function previewHref(
  preview: { href: string } | undefined,
): string | null {
  return preview
    ? `${API_BASE_URL.replace("/api/v1", "")}${preview.href}`
    : null;
}

export function formatDimensions(source: SourceAnalysis | undefined): string {
  if (source?.source_width && source.source_height) {
    return `${source.source_width} × ${source.source_height}`;
  }
  return "Unknown";
}

export function formatOutputFormats(
  configuration: ConversionSummary | undefined,
): string {
  return configuration?.formats?.length
    ? configuration.formats.map((format) => format.toUpperCase()).join(", ")
    : "Pending";
}

export function formatOutputWidths(
  configuration: ConversionSummary | undefined,
): string {
  return configuration?.widths?.length
    ? configuration.widths.map((width) => `${width}px`).join(", ")
    : "Pending";
}

export function formatVariantCount(
  configuration: ConversionSummary | undefined,
): number | "Pending" {
  return typeof configuration?.variant_count === "number"
    ? configuration.variant_count
    : "Pending";
}

export function cancelErrorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.problem?.code === "packaging_underway") {
      return "Your files are already being packaged and can no longer be cancelled.";
    }
    return error.message;
  }
  return "Cancellation could not be requested. The job will keep processing.";
}
