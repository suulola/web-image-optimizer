"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  ApiError,
  cancelJob,
  getJobEventsUrl,
  getJobStatus,
  type JobStatus,
} from "@/lib/api";
import { isActiveProcessingStatus, isTerminalStatus } from "@/lib/processing";

const FALLBACK_POLL_MS = 1500;
const NETWORK_BACKOFF_MAX_MS = 10_000;

type StreamState = "connecting" | "open" | "reconnecting" | "unsupported";

export function useJobStatusStream(jobId: string) {
  const queryClient = useQueryClient();
  const supportsEventSource =
    typeof window === "undefined" || "EventSource" in window;
  const [streamState, setStreamState] = useState<StreamState>(
    supportsEventSource ? "connecting" : "unsupported",
  );

  const statusQuery = useQuery({
    queryKey: ["job-status", jobId],
    queryFn: ({ signal }) => getJobStatus(jobId, { signal }),
    refetchInterval: (query) => {
      if (supportsEventSource) {
        return false;
      }
      const status = query.state.data;
      if (!isActiveProcessingStatus(status) || isTerminalStatus(status)) {
        return false;
      }
      return FALLBACK_POLL_MS;
    },
    refetchOnWindowFocus: true,
    retry: (_failureCount, error) => !isPermanentAccessLoss(error),
    retryDelay: (failureCount, error) => {
      if (isPermanentAccessLoss(error)) {
        return 0;
      }
      const cappedAttempt = Math.min(failureCount, 6);
      const exponentialDelay = Math.min(
        1000 * 2 ** cappedAttempt,
        NETWORK_BACKOFF_MAX_MS,
      );
      const jitter = Math.round(Math.random() * 500);
      return exponentialDelay + jitter;
    },
  });

  useEffect(() => {
    if (!supportsEventSource) {
      return;
    }
    const currentStatus = queryClient.getQueryData<JobStatus>([
      "job-status",
      jobId,
    ]);
    if (!currentStatus || isTerminalStatus(currentStatus)) {
      return;
    }

    const events = new EventSource(getJobEventsUrl(jobId), {
      withCredentials: true,
    });

    events.onopen = () => {
      setStreamState("open");
    };

    events.onerror = () => {
      setStreamState("reconnecting");
    };

    events.addEventListener("status", (event) => {
      const status = parseStatusEvent(event);
      if (!status) {
        return;
      }
      queryClient.setQueryData(["job-status", jobId], status);
      setStreamState("open");
      if (isTerminalStatus(status)) {
        events.close();
      }
    });

    events.addEventListener("stream_error", () => {
      setStreamState("reconnecting");
      void queryClient.invalidateQueries({ queryKey: ["job-status", jobId] });
    });

    return () => events.close();
  }, [jobId, queryClient, statusQuery.data?.state, supportsEventSource]);

  const cancelMutation = useMutation({
    mutationFn: () => cancelJob(jobId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["job-status", jobId] });
    },
  });
  const effectiveStreamState = supportsEventSource
    ? streamState
    : "unsupported";

  return {
    cancelMutation,
    error: statusQuery.error,
    isInitialLoading: statusQuery.isLoading,
    isPermanentAccessLoss: isPermanentAccessLoss(statusQuery.error),
    isReconnecting:
      effectiveStreamState === "reconnecting" ||
      (Boolean(statusQuery.data) &&
        (statusQuery.isRefetchError || statusQuery.failureCount > 0)),
    status: statusQuery.data,
    streamState: effectiveStreamState,
  };
}

function parseStatusEvent(event: Event): JobStatus | null {
  if (!(event instanceof MessageEvent) || typeof event.data !== "string") {
    return null;
  }
  try {
    return JSON.parse(event.data) as JobStatus;
  } catch {
    return null;
  }
}

export function isPermanentAccessLoss(error: unknown): boolean {
  return (
    error instanceof ApiError && (error.status === 401 || error.status === 404)
  );
}
