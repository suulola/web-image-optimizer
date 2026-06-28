"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";

import { ApiError, getJobStatus, retryJob } from "@/lib/api";
import {
  errorViewForStatus,
  lostAccessView,
  serviceUnavailableView,
  type JobErrorView,
} from "@/lib/job-error";

export function JobErrorPage({ jobId }: { jobId: string }) {
  const router = useRouter();
  const headingRef = useRef<HTMLHeadingElement | null>(null);
  const [retryError, setRetryError] = useState<string | null>(null);
  const statusQuery = useQuery({
    queryKey: ["job-status", jobId],
    queryFn: ({ signal }) => getJobStatus(jobId, { signal }),
    retry: false,
  });
  const retryMutation = useMutation({
    mutationFn: () => retryJob(jobId),
    onSuccess: () => {
      router.replace(`/jobs/${jobId}/processing`);
    },
    onError: () => {
      setRetryError("Retry could not be started. Upload another image.");
    },
  });

  useEffect(() => {
    window.requestAnimationFrame(() => headingRef.current?.focus());
  }, []);

  useEffect(() => {
    const status = statusQuery.data;
    if (!status) {
      return;
    }
    if (status.state === "ready_for_configuration") {
      router.replace(`/jobs/${jobId}/configure`);
      return;
    }
    if (
      status.state === "queued" ||
      status.state === "processing" ||
      status.state === "packaging"
    ) {
      router.replace(`/jobs/${jobId}/processing`);
      return;
    }
    if (status.state === "completed") {
      router.replace(`/jobs/${jobId}/results`);
      return;
    }
    if (status.state === "analyzing") {
      router.replace("/");
    }
  }, [jobId, router, statusQuery.data]);

  const view = useMemo<JobErrorView>(() => {
    if (statusQuery.error instanceof ApiError) {
      if (
        statusQuery.error.status === 401 ||
        statusQuery.error.status === 404
      ) {
        return lostAccessView();
      }
      return serviceUnavailableView();
    }
    if (statusQuery.isError) {
      return serviceUnavailableView();
    }
    return errorViewForStatus(statusQuery.data);
  }, [statusQuery.data, statusQuery.error, statusQuery.isError]);

  if (statusQuery.isLoading) {
    return (
      <main className="job-error-shell">
        <section className="job-error-panel">
          <p className="eyebrow">Checking job</p>
          <h1 ref={headingRef} tabIndex={-1}>
            Loading job state…
          </h1>
          <p>Checking whether this temporary job is still available.</p>
        </section>
      </main>
    );
  }

  return (
    <main className="job-error-shell">
      <section className={`job-error-panel job-error-${view.tone}`}>
        <span className="job-error-icon" aria-hidden="true">
          {iconForTone(view.tone)}
        </span>
        <p className="eyebrow">{labelForKind(view.kind)}</p>
        <h1 ref={headingRef} tabIndex={-1}>
          {view.heading}
        </h1>
        <p>{view.explanation}</p>
        <p className="job-error-next">{view.nextStep}</p>

        {retryError ? (
          <p className="results-inline-error" role="alert">
            {retryError}
          </p>
        ) : null}

        <div className="job-error-actions">
          {view.canRetry ? (
            <button
              type="button"
              className="button-primary px-5 py-3 text-sm"
              disabled={retryMutation.isPending}
              onClick={() => {
                setRetryError(null);
                retryMutation.mutate();
              }}
            >
              {retryMutation.isPending ? "Retrying…" : view.primaryAction}
            </button>
          ) : view.kind === "service_unavailable" ? (
            <button
              type="button"
              className="button-primary px-5 py-3 text-sm"
              onClick={() => void statusQuery.refetch()}
            >
              {view.primaryAction}
            </button>
          ) : (
            <Link href="/" className="button-primary px-5 py-3 text-sm">
              {view.primaryAction}
            </Link>
          )}

          {view.secondaryAction ? (
            <Link href="/" className="button-secondary px-5 py-3 text-sm">
              {view.secondaryAction}
            </Link>
          ) : null}
        </div>
      </section>
    </main>
  );
}

function labelForKind(kind: JobErrorView["kind"]): string {
  return {
    retryable_failed: "Retryable issue",
    terminal_failed: "Processing failed",
    cancelled: "Cancelled",
    expired: "Expired",
    lost_access: "Unavailable",
    service_unavailable: "Service unavailable",
  }[kind];
}

function iconForTone(tone: JobErrorView["tone"]): string {
  return {
    error: "!",
    warning: "!",
    info: "i",
  }[tone];
}
