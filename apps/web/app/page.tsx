"use client";

import { useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";

import { PrivacyStatement } from "@/components/PrivacyStatement";
import { UploadZone, type UploadPhase } from "@/components/UploadZone";
import {
  ApiError,
  createJob,
  createSession,
  getConfig,
  getImageCount,
  getJobStatus,
  uploadSource,
  type AppConfig,
} from "@/lib/api";

type UploadError = {
  message: string;
  recovery: string;
};

type SelectedFile = {
  file: File;
  dimensions?: {
    width: number;
    height: number;
  };
};

const SUPPORTED_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);

export default function Home() {
  const router = useRouter();
  const abortRef = useRef<AbortController | null>(null);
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

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        await createSession();
        const loadedConfig = await getConfig();
        if (!cancelled) {
          setConfig(loadedConfig);
          setConfigError(false);
        }
      } catch {
        if (!cancelled) {
          setConfigError(true);
        }
      }

      try {
        const stats = await getImageCount();
        if (!cancelled) {
          setCounter(stats.count);
        }
      } catch {
        if (!cancelled) {
          setCounter(null);
        }
      }
    }

    void load();
    return () => {
      cancelled = true;
    };
  }, []);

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

  async function handleFiles(files: FileList) {
    if (!config) {
      setUploadError(
        "Upload is temporarily unavailable.",
        "Try again in a moment.",
      );
      return;
    }
    clearTransientState();

    const validation = await validateFiles(files, config);
    if ("error" in validation) {
      setUploadError(validation.error.message, validation.error.recovery);
      return;
    }

    setSelected(validation);
    await startUpload(validation.file);
  }

  async function startUpload(file: File) {
    const controller = new AbortController();
    abortRef.current = controller;
    setPhase("uploading");
    setProgress(null);
    setLiveMessage("Uploading image...");

    try {
      const job = await createJob({
        display_filename: file.name,
        declared_size_bytes: file.size,
        declared_media_type: file.type || "application/octet-stream",
      });
      await uploadSource(job.job_id, file, {
        signal: controller.signal,
        onProgress: ({ percent }) => {
          setProgress(percent);
          if (percent !== null && percent % 10 === 0) {
            setLiveMessage(`Uploading ${percent}%`);
          }
        },
      });
      setPhase("analyzing");
      setProgress(null);
      setLiveMessage("Checking image...");
      await pollUntilAnalyzed(job.job_id);
    } catch (caught) {
      if (caught instanceof DOMException && caught.name === "AbortError") {
        resetAfterCancel();
        return;
      }
      setPhase("idle");
      setUploadError(...messageForUploadFailure(caught));
    } finally {
      abortRef.current = null;
    }
  }

  async function pollUntilAnalyzed(jobId: string) {
    for (;;) {
      await wait(1000);
      const status = await getJobStatus(jobId);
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
  }

  function cancelUpload() {
    abortRef.current?.abort();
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

  return (
    <main className="mx-auto grid w-full max-w-7xl gap-12 px-4 py-8 sm:px-6 lg:grid-cols-[1.05fr_0.95fr] lg:px-8 lg:py-14">
      <section className="flex flex-col justify-center">
        <p className="eyebrow-pill mb-4 px-4 py-2">Responsive image packs</p>
        <h1 className="hero-title max-w-4xl text-5xl sm:text-6xl lg:text-7xl">
          Turn one large image into a website-ready responsive image pack
        </h1>
        <p className="hero-copy mt-6 max-w-2xl text-lg leading-8">
          Generate optimized AVIF, WebP, JPEG, and PNG files, responsive sizes,
          implementation code, and a downloadable package.
        </p>

        <div className="mt-8 grid gap-3 sm:grid-cols-4">
          {["Upload", "Configure", "Process", "Download"].map((step, index) => (
            <div key={step} className="metric-card p-4">
              <p className="metric-index">0{index + 1}</p>
              <p className="metric-label mt-1">{step}</p>
            </div>
          ))}
        </div>

        {counter !== null ? (
          <p className="muted-copy mt-6 text-sm font-semibold">
            {formatNumber(counter)} images processed
          </p>
        ) : null}
      </section>

      <section className="space-y-4 lg:pt-10">
        {configError ? (
          <div className="service-warning p-4">
            <p className="font-semibold">Upload is temporarily unavailable.</p>
            <p className="mt-1 text-sm">
              We could not load active service limits. Retry before selecting a
              file.
            </p>
            <button
              type="button"
              className="button-warning mt-3 px-4 py-2 text-sm"
              onClick={() => {
                setConfigError(false);
                void createSession()
                  .then(getConfig)
                  .then((loadedConfig) => setConfig(loadedConfig))
                  .catch(() => setConfigError(true));
              }}
            >
              Retry
            </button>
          </div>
        ) : null}

        <UploadZone
          disabled={!config || configError}
          error={error}
          errorRef={errorRef}
          fileName={selected?.file.name}
          fileSize={selected ? formatBytes(selected.file.size) : undefined}
          limitsText={limitsText}
          onCancel={cancelUpload}
          onFilesSelected={(files) => void handleFiles(files)}
          phase={phase}
          progress={progress}
          resetFocusKey={resetFocusKey}
          serviceMessage={serviceMessage}
        />

        <PrivacyStatement />
      </section>

      <p className="sr-only" aria-live="polite">
        {liveMessage}
      </p>
    </main>
  );
}

async function validateFiles(
  files: FileList,
  config: AppConfig,
): Promise<SelectedFile | { error: UploadError }> {
  if (files.length > 1) {
    return {
      error: {
        message: "Only one image per job",
        recovery: "Choose one image",
      },
    };
  }

  const file = files.item(0);
  if (!file) {
    return {
      error: {
        message: "Upload did not finish.",
        recovery: "Retry",
      },
    };
  }

  const lowerName = file.name.toLowerCase();
  if (lowerName.endsWith(".svg") || file.type === "image/svg+xml") {
    return {
      error: {
        message: "SVG processing is not supported in this version",
        recovery: "Upload JPEG, PNG, or WebP",
      },
    };
  }

  if (file.type && !SUPPORTED_TYPES.has(file.type)) {
    return {
      error: {
        message: "Supported: JPEG, PNG, WebP",
        recovery: "Choose another",
      },
    };
  }

  if (file.size > config.limits.max_upload_bytes) {
    return {
      error: {
        message: `File too large: ${formatBytes(file.size)} selected`,
        recovery: `Choose a file up to ${formatBytes(config.limits.max_upload_bytes)}`,
      },
    };
  }

  const dimensions = await readImageDimensions(file);
  if (
    dimensions &&
    (dimensions.width > config.limits.max_width ||
      dimensions.height > config.limits.max_height)
  ) {
    return {
      error: {
        message: `Dimensions exceeded: ${formatNumber(dimensions.width)} × ${formatNumber(
          dimensions.height,
        )} px`,
        recovery: `Resize to ${formatNumber(config.limits.max_width)} px or less`,
      },
    };
  }

  return { file, dimensions: dimensions ?? undefined };
}

function readImageDimensions(
  file: File,
): Promise<{ width: number; height: number } | null> {
  return new Promise((resolve) => {
    const url = URL.createObjectURL(file);
    const image = new Image();
    image.onload = () => {
      URL.revokeObjectURL(url);
      resolve({ width: image.naturalWidth, height: image.naturalHeight });
    };
    image.onerror = () => {
      URL.revokeObjectURL(url);
      resolve(null);
    };
    image.src = url;
  });
}

function messageForUploadFailure(error: unknown): [string, string] {
  if (error instanceof ApiError) {
    if (error.status === 401) {
      return ["Lost access to this job.", "Start a new upload."];
    }
    const category = error.problem?.code;
    return messageForFailureCategory(category, error.problem?.detail);
  }
  return ["Upload didn't finish", "Retry"];
}

function messageForFailureCategory(
  category?: string,
  fallback?: string,
): [string, string] {
  switch (category) {
    case "animated_image":
      return [
        "Animated images not supported; consider MP4/WebM",
        "Choose a static image",
      ];
    case "unsupported_format":
      return ["Supported: JPEG, PNG, WebP", "Choose another"];
    case "source_too_large":
      return [fallback || "Dimensions exceeded", "Resize and retry"];
    case "source_unreadable":
      return ["Could not read as a valid image", "Try another file"];
    case "file_too_large":
      return [fallback || "File too large", "Choose smaller"];
    default:
      return [fallback || "Upload didn't finish", "Retry"];
  }
}

function formatBytes(bytes: number): string {
  const mib = bytes / 1024 / 1024;
  if (Math.abs(mib - Math.round(mib)) < 0.05) {
    return `${Math.round(mib)} MB`;
  }
  return `${mib.toFixed(1)} MB`;
}

function formatNumber(value: number): string {
  return new Intl.NumberFormat("en-US").format(value);
}

function wait(ms: number): Promise<void> {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}
