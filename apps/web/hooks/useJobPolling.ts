"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { ApiError, cancelJob, getJobStatus, type JobStatus } from "@/lib/api";

const DEFAULT_ACTIVE_POLL_MS = 1500;
const DEFAULT_NETWORK_BACKOFF_MAX_MS = 10_000;

const TERMINAL_STATES = new Set<JobStatus["state"]>([
  "completed",
  "failed",
  "cancelled",
  "expired",
]);

const PROCESSING_STATES = new Set<JobStatus["state"]>([
  "queued",
  "processing",
  "packaging",
]);

export function useJobPolling(jobId: string) {
  const queryClient = useQueryClient();

  const statusQuery = useQuery({
    queryKey: ["job-status", jobId],
    queryFn: ({ signal }) => getJobStatus(jobId, { signal }),
    refetchInterval: (query) => {
      const status = query.state.data;
      if (!status || TERMINAL_STATES.has(status.state)) {
        return false;
      }
      if (!PROCESSING_STATES.has(status.state)) {
        return false;
      }
      return intervalForStatus(status);
    },
    refetchIntervalInBackground: false,
    retry: (_failureCount, error) => !isPermanentAccessLoss(error),
    retryDelay: (failureCount, error) => {
      if (isPermanentAccessLoss(error)) {
        return 0;
      }
      const cappedAttempt = Math.min(failureCount, 6);
      const exponentialDelay = Math.min(
        1000 * 2 ** cappedAttempt,
        DEFAULT_NETWORK_BACKOFF_MAX_MS,
      );
      const jitter = Math.round(Math.random() * 500);
      return exponentialDelay + jitter;
    },
  });

  const cancelMutation = useMutation({
    mutationFn: () => cancelJob(jobId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["job-status", jobId] });
    },
  });

  return {
    cancelMutation,
    error: statusQuery.error,
    isInitialLoading: statusQuery.isLoading,
    isPermanentAccessLoss: isPermanentAccessLoss(statusQuery.error),
    isReconnecting:
      Boolean(statusQuery.data) &&
      (statusQuery.isRefetchError || statusQuery.failureCount > 0),
    status: statusQuery.data,
  };
}

function intervalForStatus(status: JobStatus): number {
  const seconds =
    status.state === "queued" ||
    status.state === "processing" ||
    status.state === "packaging"
      ? status.polling?.[status.state]
      : undefined;
  return typeof seconds === "number" ? seconds * 1000 : DEFAULT_ACTIVE_POLL_MS;
}

export function isPermanentAccessLoss(error: unknown): boolean {
  return (
    error instanceof ApiError && (error.status === 401 || error.status === 404)
  );
}

export function isTerminalStatus(status: JobStatus | undefined): boolean {
  return Boolean(status && TERMINAL_STATES.has(status.state));
}
