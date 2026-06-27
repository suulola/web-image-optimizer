"use client";

import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";

import {
  getJobStatus,
  getManifest,
  renderCodePreview,
  requestDownload,
  type CodePreviewInput,
} from "@/lib/api";

const CODE_PREVIEW_DEBOUNCE_MS = 350;

export function useResultsJob(jobId: string) {
  const statusQuery = useQuery({
    queryKey: ["job-status", jobId],
    queryFn: ({ signal }) => getJobStatus(jobId, { signal }),
  });

  const manifestQuery = useQuery({
    queryKey: ["job-manifest", jobId],
    queryFn: ({ signal }) => getManifest(jobId, { signal }),
    enabled: statusQuery.data?.state === "completed",
  });

  const assetDownloadMutation = useMutation({
    mutationFn: (assetId: string) =>
      requestDownload(jobId, { kind: "asset", asset_id: assetId }),
  });

  const packageDownloadMutation = useMutation({
    mutationFn: () => requestDownload(jobId, { kind: "package" }),
  });

  return {
    assetDownloadMutation,
    isError: statusQuery.isError || manifestQuery.isError,
    isLoading: statusQuery.isLoading || manifestQuery.isLoading,
    manifest: manifestQuery.data,
    packageDownloadMutation,
    status: statusQuery.data,
    statusError: statusQuery.error ?? manifestQuery.error,
  };
}

export function useCodePreview(jobId: string, codeInput: CodePreviewInput) {
  const debouncedCodeInput = useDebouncedValue(
    codeInput,
    CODE_PREVIEW_DEBOUNCE_MS,
  );

  const codeQuery = useQuery({
    queryKey: ["job-code", jobId, debouncedCodeInput],
    queryFn: ({ signal }) =>
      renderCodePreview(jobId, debouncedCodeInput, {
        signal,
      }),
  });

  return {
    code: codeQuery.data?.code,
    codeError: codeQuery.error,
    isCodeLoading: codeQuery.isFetching,
  };
}

function useDebouncedValue<T>(value: T, delayMs: number): T {
  const [debounced, setDebounced] = useState(value);
  const serializedValue = useMemo(() => JSON.stringify(value), [value]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setDebounced(value);
    }, delayMs);
    return () => window.clearTimeout(timer);
  }, [delayMs, serializedValue, value]);

  return debounced;
}
