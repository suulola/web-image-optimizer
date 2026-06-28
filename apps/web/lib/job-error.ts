import type { JobStatus } from "@/lib/api";

export type JobErrorKind =
  | "retryable_failed"
  | "terminal_failed"
  | "cancelled"
  | "expired"
  | "lost_access"
  | "service_unavailable";

export type JobErrorView = {
  kind: JobErrorKind;
  tone: "error" | "warning" | "info";
  heading: string;
  explanation: string;
  nextStep: string;
  primaryAction: string;
  secondaryAction?: string;
  canRetry: boolean;
};

const FAILURE_COPY: Record<string, string> = {
  encoder_failure: "One of the required image encoders encountered an error.",
  conversion_failed: "One of the required image encoders encountered an error.",
  processing_limit: "The image exceeded processing limits.",
  output_limit:
    "The requested outputs exceeded the job size limit. Choose fewer formats or widths, or reduce quality.",
  source_unreadable: "The image could not be read after upload.",
  packaging_failure: "The download package could not be created.",
  packaging_failed: "The download package could not be created.",
  temporary_worker:
    "A temporary issue interrupted processing. No incomplete package was created.",
};

export function errorViewForStatus(
  status: JobStatus | undefined,
): JobErrorView {
  if (!status) {
    return lostAccessView();
  }
  if (status.state === "failed") {
    const retryable = Boolean(status.failure_retryable);
    return {
      kind: retryable ? "retryable_failed" : "terminal_failed",
      tone: retryable ? "warning" : "error",
      heading: retryable
        ? "We could not finish your image pack"
        : "This image could not be processed",
      explanation: failureExplanation(status.failure_category, retryable),
      nextStep: retryable
        ? "Retry the same conversion or upload another image."
        : "Upload another image and adjust the source or output settings if needed.",
      primaryAction: retryable ? "Retry conversion" : "Upload another image",
      secondaryAction: retryable ? "Upload another image" : undefined,
      canRetry: retryable,
    };
  }
  if (status.state === "cancelled") {
    return {
      kind: "cancelled",
      tone: "info",
      heading: "Conversion cancelled",
      explanation: "Partial generated files are being deleted.",
      nextStep: "Upload another image when you are ready.",
      primaryAction: "Upload another image",
      canRetry: false,
    };
  }
  if (status.state === "expired") {
    return {
      kind: "expired",
      tone: "info",
      heading: "These files have expired",
      explanation:
        "The source, generated files, and ZIP were temporary. They were deleted after the retention period and cannot be restored.",
      nextStep: "Upload the image again to create a new temporary package.",
      primaryAction: "Upload the image again",
      canRetry: false,
    };
  }
  return lostAccessView();
}

export function lostAccessView(): JobErrorView {
  return {
    kind: "lost_access",
    tone: "warning",
    heading: "This temporary job is unavailable",
    explanation:
      "The session may have expired or this browser no longer has access.",
    nextStep: "Start a new conversion from this browser.",
    primaryAction: "Start a new conversion",
    canRetry: false,
  };
}

export function serviceUnavailableView(): JobErrorView {
  return {
    kind: "service_unavailable",
    tone: "warning",
    heading: "Image optimization is temporarily unavailable",
    explanation:
      "The service could not load the current job state. This may be temporary.",
    nextStep: "Try again, or return home and start over later.",
    primaryAction: "Try again",
    secondaryAction: "Return to home",
    canRetry: false,
  };
}

function failureExplanation(
  category: string | undefined,
  retryable: boolean,
): string {
  if (retryable) {
    return FAILURE_COPY.temporary_worker;
  }
  if (!category) {
    return "An unexpected error occurred during processing.";
  }
  return (
    FAILURE_COPY[category] || "An unexpected error occurred during processing."
  );
}
