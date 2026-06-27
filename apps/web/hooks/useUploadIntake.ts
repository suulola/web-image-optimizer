"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import {
  createJob,
  createSession,
  getConfig,
  getImageCount,
  getJobStatus,
  uploadSource,
  type AppConfig,
} from "@/lib/api";
import { formatBytes, formatNumber } from "@/lib/format";
import {
  isAbortError,
  messageForFailureCategory,
  messageForUploadFailure,
} from "@/lib/upload-errors";
import type {
  SelectedFile,
  UploadError,
  UploadPhase,
} from "@/lib/upload-types";
import { validateUploadFiles } from "@/lib/upload-validation";

const ANALYSIS_POLL_INTERVAL_MS = 1000;

export function useUploadIntake() {
  const router = useRouter();
  const activeControllerRef = useRef<AbortController | null>(null);
  const isMountedRef = useRef(true);
  const errorRef = useRef<HTMLDivElement | null>(null);
  const [config, setConfig] = useState<AppConfig | null>(null);
  const [configError, setConfigError] = useState(false);
  const [counter, setCounter] = useState<number | null>(null);
  const [selected, setSelected] = useState<SelectedFile | null>(null);
  const [phase, setPhase] = useState<UploadPhase>("idle");
  const [progress, setProgress] = useState<number | null>(null);
  const [error, setError] = useState<UploadError | null>(null);
  const [serviceMessage, setServiceMessage] = useState<string | undefined>();
  const [resetFocusKey, setResetFocusKey] = useState(0);
  const [liveMessage, setLiveMessage] = useState("");

  const loadConfig = useCallback(async () => {
    try {
      await createSession();
      const loadedConfig = await getConfig();
      if (isMountedRef.current) {
        setConfig(loadedConfig);
        setConfigError(false);
      }
    } catch {
      if (isMountedRef.current) {
        setConfigError(true);
      }
    }
  }, []);

  const loadCounter = useCallback(async () => {
    try {
      const stats = await getImageCount();
      if (isMountedRef.current) {
        setCounter(stats.count);
      }
    } catch {
      if (isMountedRef.current) {
        setCounter(null);
      }
    }
  }, []);

  useEffect(() => {
    isMountedRef.current = true;
    const startupTimer = window.setTimeout(() => {
      void Promise.all([loadConfig(), loadCounter()]);
    }, 0);

    return () => {
      window.clearTimeout(startupTimer);
      isMountedRef.current = false;
      activeControllerRef.current?.abort();
    };
  }, [loadConfig, loadCounter]);

  useEffect(() => {
    if (error) {
      errorRef.current?.focus();
    }
  }, [error]);

  const limitsText = useMemo(() => {
    if (!config) {
      return "Loading active upload limits...";
    }
    return `Up to ${formatBytes(config.limits.max_upload_bytes)}, max ${formatNumber(
      config.limits.max_width,
    )} px`;
  }, [config]);

  async function retryConfig() {
    setConfigError(false);
    await loadConfig();
  }

  async function handleFiles(files: FileList) {
    if (!config) {
      setUploadError(
        "Upload is temporarily unavailable.",
        "Try again in a moment.",
      );
      return;
    }
    clearTransientState();

    const validation = await validateUploadFiles(files, config);
    if (!isMountedRef.current) {
      return;
    }
    if ("error" in validation) {
      setUploadError(validation.error.message, validation.error.recovery);
      return;
    }

    setSelected(validation);
    await startUpload(validation.file);
  }

  async function startUpload(file: File) {
    activeControllerRef.current?.abort();
    const controller = new AbortController();
    activeControllerRef.current = controller;
    setPhase("uploading");
    setProgress(null);
    setLiveMessage("Uploading image...");

    try {
      const job = await createJob({
        display_filename: file.name,
        declared_size_bytes: file.size,
        declared_media_type: file.type || "application/octet-stream",
      });
      throwIfAborted(controller.signal);

      await uploadSource(job.job_id, file, {
        signal: controller.signal,
        onProgress: ({ percent }) => {
          if (!isMountedRef.current || controller.signal.aborted) {
            return;
          }
          setProgress(percent);
          if (percent !== null && percent % 10 === 0) {
            setLiveMessage(`Uploading ${percent}%`);
          }
        },
      });
      throwIfAborted(controller.signal);

      setPhase("analyzing");
      setProgress(null);
      setLiveMessage("Checking image...");
      await pollUntilAnalyzed(job.job_id, controller.signal);
    } catch (caught) {
      if (!isMountedRef.current) {
        return;
      }
      if (isAbortError(caught)) {
        if (activeControllerRef.current === controller) {
          resetAfterCancel();
        }
        return;
      }
      setPhase("idle");
      setUploadError(...messageForUploadFailure(caught));
    } finally {
      if (activeControllerRef.current === controller) {
        activeControllerRef.current = null;
      }
    }
  }

  async function pollUntilAnalyzed(jobId: string, signal: AbortSignal) {
    while (!signal.aborted) {
      await wait(ANALYSIS_POLL_INTERVAL_MS, signal);
      const status = await getJobStatus(jobId, { signal });
      throwIfAborted(signal);

      if (status.state === "ready_for_configuration") {
        setLiveMessage("Image analyzed. Configure your output.");
        router.push(`/jobs/${jobId}/configure`);
        return;
      }
      if (status.state === "failed") {
        setPhase("idle");
        setUploadError(
          ...messageForFailureCategory(status.failure_category, status.message),
        );
        return;
      }
      if (status.state === "cancelled" || status.state === "expired") {
        setPhase("idle");
        setUploadError("Upload did not finish.", "Retry with the same image.");
        return;
      }
    }
    throw new DOMException("Polling aborted", "AbortError");
  }

  function cancelUpload() {
    activeControllerRef.current?.abort();
  }

  function resetAfterCancel() {
    setPhase("idle");
    setProgress(null);
    setSelected(null);
    setError(null);
    setServiceMessage("Upload cancelled.");
    setLiveMessage("Upload cancelled.");
    setResetFocusKey((value) => value + 1);
  }

  function clearTransientState() {
    setError(null);
    setServiceMessage(undefined);
    setLiveMessage("");
  }

  function setUploadError(message: string, recovery: string) {
    setError({ message, recovery });
    setServiceMessage(undefined);
    setLiveMessage(message);
  }

  return {
    cancelUpload,
    config,
    configError,
    counter,
    error,
    errorRef,
    handleFiles,
    limitsText,
    liveMessage,
    phase,
    progress,
    resetFocusKey,
    retryConfig,
    selected,
    serviceMessage,
  };
}

function wait(ms: number, signal: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal.aborted) {
      reject(new DOMException("Wait aborted", "AbortError"));
      return;
    }

    const timeoutId = window.setTimeout(() => {
      signal.removeEventListener("abort", abort);
      resolve();
    }, ms);

    function abort() {
      window.clearTimeout(timeoutId);
      reject(new DOMException("Wait aborted", "AbortError"));
    }

    signal.addEventListener("abort", abort, { once: true });
  });
}

function throwIfAborted(signal: AbortSignal) {
  if (signal.aborted) {
    throw new DOMException("Operation aborted", "AbortError");
  }
}
