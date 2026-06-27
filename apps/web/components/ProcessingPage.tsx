"use client";

import Image from "next/image";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import type { RefObject } from "react";

import { useJobStatusStream } from "@/hooks/useJobStatusStream";
import {
  ApiError,
  type ConversionSummary,
  type SourceAnalysis,
} from "@/lib/api";
import {
  STAGE_VIEW,
  cancelErrorMessage,
  formatDimensions,
  formatOutputFormats,
  formatOutputWidths,
  formatVariantCount,
  isProcessState,
  previewHref,
  progressLabel,
  stageDescription,
} from "@/lib/processing";

export function ProcessingPage({ jobId }: { jobId: string }) {
  const router = useRouter();
  const [cancelRequested, setCancelRequested] = useState(false);
  const [cancelError, setCancelError] = useState<string | null>(null);
  const [isCancelDialogOpen, setIsCancelDialogOpen] = useState(false);
  const cancelButtonRef = useRef<HTMLButtonElement | null>(null);

  const {
    cancelMutation,
    error,
    isInitialLoading,
    isPermanentAccessLoss,
    isReconnecting,
    status,
  } = useJobStatusStream(jobId);

  useEffect(() => {
    if (isPermanentAccessLoss) {
      router.replace(`/jobs/${jobId}/error?reason=lost-access`);
    }
  }, [isPermanentAccessLoss, jobId, router]);

  useEffect(() => {
    if (!status) {
      return;
    }
    if (status.state === "completed") {
      window.sessionStorage.setItem("web-image-optimizer:focus-results", jobId);
      router.replace(`/jobs/${jobId}/results`);
      return;
    }
    if (status.state === "failed") {
      const query = new URLSearchParams({
        state: "failed",
        retryable: String(Boolean(status.failure_retryable)),
      });
      if (status.failure_category) {
        query.set("category", status.failure_category);
      }
      router.replace(`/jobs/${jobId}/error?${query.toString()}`);
      return;
    }
    if (status.state === "cancelled" || status.state === "expired") {
      router.replace(`/jobs/${jobId}/error?state=${status.state}`);
      return;
    }
    if (status.state === "ready_for_configuration") {
      router.replace(`/jobs/${jobId}/configure`);
      return;
    }
    if (status.state === "analyzing") {
      router.replace("/");
    }
  }, [jobId, router, status]);

  const processStatus = isProcessState(status) ? status : null;
  const progress = processStatus?.progress;
  const stage = processStatus ? STAGE_VIEW[processStatus.state] : null;
  const progressText = useMemo(
    () => progressLabel(processStatus),
    [processStatus],
  );

  async function requestCancellation(confirm: boolean) {
    if (!processStatus || cancelRequested || cancelMutation.isPending) {
      return;
    }
    if (confirm) {
      setIsCancelDialogOpen(true);
      return;
    }
    setCancelError(null);
    setCancelRequested(true);
    try {
      await cancelMutation.mutateAsync();
    } catch (error) {
      setCancelRequested(false);
      setCancelError(cancelErrorMessage(error));
    }
  }

  async function confirmProcessingCancellation() {
    setIsCancelDialogOpen(false);
    await requestCancellation(false);
  }

  if (isInitialLoading && !status) {
    return (
      <ProcessingMessage
        eyebrow="Processing"
        title="Loading job status…"
        message="Restoring this job from the URL and checking the latest server state."
      />
    );
  }

  if (status?.state === "completed") {
    return (
      <ProcessingMessage
        eyebrow="Complete"
        title="Your image pack is ready."
        message="Opening the results page…"
        liveMessage="Your image pack is ready."
      />
    );
  }

  if (
    status?.state === "failed" ||
    status?.state === "cancelled" ||
    status?.state === "expired"
  ) {
    return (
      <ProcessingMessage
        eyebrow="Processing"
        title="Opening job details…"
        message="Redirecting to the current job state."
      />
    );
  }

  if (!processStatus || !stage) {
    return (
      <ProcessingMessage
        eyebrow="Processing"
        title="Checking job status…"
        message={
          error instanceof ApiError
            ? error.message
            : "Waiting for the latest server response."
        }
      />
    );
  }

  const isCancelling = cancelRequested || cancelMutation.isPending;
  const canCancel = Boolean(processStatus.can_cancel) && !isCancelling;
  const isPackaging = processStatus.state === "packaging";

  return (
    <main className="processing-shell">
      <span className="sr-only" aria-live="polite" aria-atomic="true">
        {stage.label}
      </span>

      <header className="processing-header">
        <div>
          <p className="eyebrow">Processing</p>
          <h1>Creating your image pack</h1>
          <p>
            Processing continues on the server if you close or refresh this
            page.
          </p>
        </div>
        <div className="processing-status-chip" aria-hidden="true">
          {isReconnecting ? "Reconnecting…" : stage.label}
        </div>
      </header>

      <div className="processing-layout">
        <section className="processing-panel processing-main-panel">
          <div className="processing-stage-header">
            <p className="eyebrow">Current stage</p>
            <h2>{stage.label}</h2>
            <p>{stageDescription(processStatus)}</p>
          </div>

          {processStatus.retrying?.active ? (
            <p className="processing-retry-copy">
              {processStatus.retrying.message ||
                "Retrying a temporary processing issue..."}
            </p>
          ) : null}

          {isReconnecting ? (
            <p className="processing-reconnect" aria-hidden="true">
              Reconnecting…
            </p>
          ) : null}

          <ProcessingProgress
            label={progressText}
            percent={progress?.percent ?? null}
          />

          <div className="processing-actions">
            {processStatus.state === "queued" ? (
              <button
                ref={cancelButtonRef}
                type="button"
                className="button-secondary px-5 py-3 text-sm"
                disabled={!canCancel}
                onClick={() => void requestCancellation(false)}
              >
                {isCancelling ? "Cancelling…" : "Cancel conversion"}
              </button>
            ) : null}

            {processStatus.state === "processing" ? (
              <button
                ref={cancelButtonRef}
                type="button"
                className="button-secondary px-5 py-3 text-sm"
                disabled={!canCancel}
                onClick={() => void requestCancellation(true)}
              >
                {isCancelling ? "Cancelling…" : "Cancel processing"}
              </button>
            ) : null}

            {isPackaging ? (
              <p className="processing-cancel-disabled">
                Your files are being packaged and will be ready shortly.
              </p>
            ) : null}
          </div>

          {cancelError ? (
            <p className="processing-cancel-error" role="alert">
              {cancelError}
            </p>
          ) : null}
        </section>

        <aside className="processing-sidebar" aria-label="Job summary">
          <SourceCard
            source={processStatus.source}
            preview={processStatus.preview}
          />
          <RequestSummary configuration={processStatus.configuration} />
        </aside>
      </div>

      <CancelProcessingDialog
        isOpen={isCancelDialogOpen}
        returnFocusTo={cancelButtonRef}
        onClose={() => setIsCancelDialogOpen(false)}
        onConfirm={() => void confirmProcessingCancellation()}
      />
    </main>
  );
}

function ProcessingMessage({
  eyebrow,
  liveMessage,
  message,
  title,
}: {
  eyebrow: string;
  liveMessage?: string;
  message: string;
  title: string;
}) {
  return (
    <main className="processing-shell">
      {liveMessage ? (
        <span className="sr-only" aria-live="polite" aria-atomic="true">
          {liveMessage}
        </span>
      ) : null}
      <section className="processing-message">
        <p className="eyebrow">{eyebrow}</p>
        <h1>{title}</h1>
        <p>{message}</p>
      </section>
    </main>
  );
}

function SourceCard({
  preview,
  source,
}: {
  preview: { href: string } | undefined;
  source: SourceAnalysis | undefined;
}) {
  const filename = source?.display_filename || "Uploaded image";
  const imagePreviewHref = previewHref(preview);

  return (
    <section className="processing-panel processing-source-card">
      <h2>Source image</h2>
      <div className="processing-preview-frame">
        {imagePreviewHref ? (
          <Image
            src={imagePreviewHref}
            alt=""
            width={source?.source_width || 800}
            height={source?.source_height || 600}
            unoptimized
          />
        ) : (
          <span>No preview</span>
        )}
      </div>
      <dl>
        <div>
          <dt>File</dt>
          <dd>{filename}</dd>
        </div>
        <div>
          <dt>Dimensions</dt>
          <dd>{formatDimensions(source)}</dd>
        </div>
      </dl>
    </section>
  );
}

function RequestSummary({
  configuration,
}: {
  configuration: ConversionSummary | undefined;
}) {
  const formats = formatOutputFormats(configuration);
  const widths = formatOutputWidths(configuration);
  const variantCount = formatVariantCount(configuration);

  return (
    <section className="processing-panel processing-request-card">
      <h2>Requested output</h2>
      <dl>
        <div>
          <dt>Formats</dt>
          <dd>{formats}</dd>
        </div>
        <div>
          <dt>Widths</dt>
          <dd>{widths}</dd>
        </div>
        <div>
          <dt>Total assets</dt>
          <dd>{variantCount}</dd>
        </div>
      </dl>
    </section>
  );
}

function ProcessingProgress({
  label,
  percent,
}: {
  label: string;
  percent: number | null;
}) {
  const isDeterminate = typeof percent === "number";

  return (
    <div className="processing-progress">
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

function CancelProcessingDialog({
  isOpen,
  onClose,
  onConfirm,
  returnFocusTo,
}: {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: () => void;
  returnFocusTo: RefObject<HTMLButtonElement | null>;
}) {
  const dialogRef = useRef<HTMLDialogElement | null>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) {
      return;
    }
    if (isOpen && !dialog.open) {
      dialog.showModal();
    } else if (!isOpen && dialog.open) {
      dialog.close();
    }
  }, [isOpen]);

  function closeDialog() {
    onClose();
    window.setTimeout(() => returnFocusTo.current?.focus(), 0);
  }

  return (
    <dialog
      ref={dialogRef}
      className="processing-dialog"
      aria-labelledby="cancel-processing-title"
      onCancel={closeDialog}
      onClose={() => window.setTimeout(() => returnFocusTo.current?.focus(), 0)}
    >
      <h2 id="cancel-processing-title">Generated files will be deleted.</h2>
      <p>Cancel processing? Any partial generated files will be deleted.</p>
      <div className="processing-dialog-actions">
        <button
          type="button"
          className="button-primary px-5 py-3 text-sm"
          onClick={onConfirm}
        >
          Cancel processing
        </button>
        <button
          type="button"
          className="button-secondary px-5 py-3 text-sm"
          onClick={closeDialog}
        >
          Keep processing
        </button>
      </div>
    </dialog>
  );
}
