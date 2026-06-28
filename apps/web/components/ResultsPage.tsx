"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef } from "react";

import { AssetsList } from "@/components/results/AssetsList";
import { CodeSection } from "@/components/results/CodeSection";
import { CompletionHeader } from "@/components/results/CompletionHeader";
import { ExpirationNotice } from "@/components/results/ExpirationNotice";
import { OverviewMetrics } from "@/components/results/OverviewMetrics";
import { WarningsPanel } from "@/components/results/WarningsPanel";
import { useResultsJob } from "@/hooks/useResultsJob";
import { ApiError } from "@/lib/api";

export function ResultsPage({ jobId }: { jobId: string }) {
  const router = useRouter();
  const headingRef = useRef<HTMLHeadingElement | null>(null);
  const {
    assetDownloadMutation,
    isError,
    isLoading,
    manifest,
    packageDownloadMutation,
    status,
    statusError,
  } = useResultsJob(jobId);

  useEffect(() => {
    if (statusError) {
      router.replace(`/jobs/${jobId}/error`);
      return;
    }
    if (!status) {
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
    if (status.state === "ready_for_configuration") {
      router.replace(`/jobs/${jobId}/configure`);
      return;
    }
    if (status.state === "failed") {
      router.replace(`/jobs/${jobId}/error?state=failed`);
      return;
    }
    if (status.state === "cancelled" || status.state === "expired") {
      router.replace(`/jobs/${jobId}/error?state=${status.state}`);
      return;
    }
    if (status.state === "analyzing") {
      router.replace("/");
    }
  }, [jobId, router, status, statusError]);

  useEffect(() => {
    if (
      window.sessionStorage.getItem("web-image-optimizer:focus-results") ===
      jobId
    ) {
      window.sessionStorage.removeItem("web-image-optimizer:focus-results");
      window.requestAnimationFrame(() => headingRef.current?.focus());
    }
  }, [jobId]);

  function optimizeAnother() {
    window.localStorage.removeItem(`web-image-optimizer:configure:${jobId}`);
    window.sessionStorage.removeItem("web-image-optimizer:focus-results");
  }

  if (isLoading) {
    return (
      <ResultsMessage
        eyebrow="Results"
        title="Loading your image pack…"
        message="Fetching the completed manifest and generated code."
      />
    );
  }

  if (status && status.state !== "completed") {
    return (
      <ResultsMessage
        eyebrow="Results"
        title="Opening the current job state…"
        message="This job is not on the results step yet."
      />
    );
  }

  if (isError || !manifest) {
    return (
      <ResultsMessage
        eyebrow="Results"
        title="Could not load these results."
        message={
          statusError instanceof ApiError && statusError.status === 404
            ? "This job is unavailable or has expired."
            : "Refresh the page or upload another image."
        }
      />
    );
  }

  return (
    <main className="results-shell">
      <span className="sr-only" aria-live="polite" aria-atomic="true">
        Your image pack is ready.
      </span>
      <CompletionHeader
        headingRef={headingRef}
        manifest={manifest}
        packageDownloadMutation={packageDownloadMutation}
      />
      <OverviewMetrics manifest={manifest} />
      <WarningsPanel manifest={manifest} />
      <AssetsList
        manifest={manifest}
        assetDownloadMutation={assetDownloadMutation}
      />
      <CodeSection jobId={jobId} manifest={manifest} />
      <ExpirationNotice
        manifest={manifest}
        onOptimizeAnother={optimizeAnother}
      />
    </main>
  );
}

function ResultsMessage({
  eyebrow,
  message,
  title,
}: {
  eyebrow: string;
  message: string;
  title: string;
}) {
  return (
    <main className="results-shell">
      <section className="results-message">
        <p className="eyebrow">{eyebrow}</p>
        <h1>{title}</h1>
        <p>{message}</p>
      </section>
    </main>
  );
}
