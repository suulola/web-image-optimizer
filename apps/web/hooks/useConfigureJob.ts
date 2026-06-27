"use client";

import { useMutation, useQuery } from "@tanstack/react-query";

import {
  getConfig,
  getJobStatus,
  submitConversion,
  type SubmitConversionInput,
} from "@/lib/api";

export function useConfigureJob(jobId: string) {
  const configQuery = useQuery({
    queryKey: ["config"],
    queryFn: ({ signal }) => getConfig({ signal }),
  });

  const statusQuery = useQuery({
    queryKey: ["job-status", jobId],
    queryFn: ({ signal }) => getJobStatus(jobId, { signal }),
  });

  const conversionMutation = useMutation({
    mutationFn: (payload: SubmitConversionInput) =>
      submitConversion(jobId, payload),
  });

  return {
    config: configQuery.data,
    conversionMutation,
    error: configQuery.error ?? statusQuery.error,
    isError: configQuery.isError || statusQuery.isError,
    isLoading: configQuery.isLoading || statusQuery.isLoading,
    status: statusQuery.data,
  };
}
