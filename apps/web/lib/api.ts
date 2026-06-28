export const API_BASE_URL = "/api/v1";

export type ApiProblem = {
  code?: string;
  detail?: string;
  field?: string;
  status?: number;
  title?: string;
};

export class ApiError extends Error {
  status: number;
  problem?: ApiProblem;

  constructor(message: string, status: number, problem?: ApiProblem) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.problem = problem;
  }
}

export type AppConfig = {
  api_version: string;
  configuration_schema_version: number;
  supported_inputs: string[];
  supported_outputs: string[];
  limits: {
    max_upload_bytes: number;
    max_width: number;
    max_height: number;
    max_pixels: number;
    max_output_widths: number;
    max_variants: number;
    max_generated_image_bytes: number;
    max_job_artifact_bytes: number;
  };
  width_presets: number[];
  retention_seconds: number;
  quality_defaults: {
    avif: number;
    webp: number;
    jpeg: number;
  };
};

export type ImageCount = {
  count: number;
  as_of: string;
};

export type CreateJobInput = {
  display_filename: string;
  declared_size_bytes: number;
  declared_media_type: string;
};

export type CreateJobResponse = {
  job_id: string;
  state: "uploading";
  upload_expires_at: string;
  links: {
    upload: string;
    status: string;
  };
};

export type UploadSourceResponse = {
  job_id: string;
  state: "analyzing";
};

export type OutputFormat = "avif" | "webp" | "jpeg" | "png";

export type ImageRole = "hero_lcp" | "above_fold" | "below_fold" | "logo_icon";

export type SourceAnalysis = {
  display_filename?: string;
  source_format?: string;
  source_width?: number;
  source_height?: number;
  aspect_ratio?: number;
  has_alpha?: boolean;
  meaningful_transparency?: boolean;
  size_bytes?: number;
};

export type SourceRecommendations = {
  formats?: OutputFormat[];
  widths?: number[];
  quality?: Partial<Record<Exclude<OutputFormat, "png">, number>>;
  classification?: "likely_photograph" | "likely_graphic" | "unknown" | string;
  messages?: Array<{
    code?: string;
    severity?: string;
    message?: string;
    title?: string;
  }>;
};

export type JobStatus =
  | {
      job_id: string;
      state: "ready_for_configuration";
      ui_stage: "configure";
      polling?: PollingIntervals;
      source: SourceAnalysis;
      recommendations: SourceRecommendations;
      preview: { href: string };
    }
  | {
      job_id: string;
      state: "analyzing" | "queued" | "processing" | "packaging";
      ui_stage: "upload" | "process";
      polling?: PollingIntervals;
      source?: SourceAnalysis;
      configuration?: ConversionSummary;
      preview?: { href: string };
      progress?: {
        completed_units: number | null;
        total_units: number | null;
        percent: number | null;
      };
      can_cancel?: boolean;
      retrying?: {
        active: boolean;
        message: string | null;
      };
    }
  | {
      job_id: string;
      state: "failed";
      ui_stage: "error";
      polling?: PollingIntervals;
      failure_category?: string;
      failure_retryable?: boolean;
      message?: string;
    }
  | {
      job_id: string;
      state: "cancelled" | "expired" | "completed";
      ui_stage: "error" | "download";
      polling?: PollingIntervals;
      message?: string;
    };

export type PollingIntervals = {
  analyzing?: number;
  queued?: number;
  processing?: number;
  packaging?: number;
  network_failure_max_backoff?: number;
};

export type ConversionSummary = {
  formats?: OutputFormat[];
  widths?: number[];
  variant_count?: number;
};

export type SubmitConversionInput = {
  configuration_schema_version: number;
  formats: OutputFormat[];
  widths: number[];
  quality: Partial<Record<Exclude<OutputFormat, "png">, number>>;
  jpeg_background: string | null;
  confirmed_upscaled_widths: number[];
  image_role: ImageRole;
  sizes: string;
  asset_path: string;
  alt_text: string;
  decorative: boolean;
  include_preload: boolean;
  code_targets: string[];
};

export type SubmitConversionResponse = {
  job_id: string;
  state: "queued";
  variant_count: number;
};

export type CancelJobResponse = {
  job_id: string;
  state: string;
  cancellation_requested: boolean;
};

export type RetryJobResponse = {
  job_id: string;
  state: "queued";
};

export type ManifestSource = {
  display_filename: string;
  format: string;
  size_bytes: number;
  width: number;
  height: number;
  transparency: string;
  classification: string;
};

export type ManifestConfiguration = {
  formats: OutputFormat[];
  widths: number[];
  quality: Record<string, number | string>;
  image_role: ImageRole | string;
  sizes: string;
  fallback_format: OutputFormat;
  asset_path: string;
  alt_text: string;
  decorative: boolean;
  preload: boolean;
  code_targets: string[];
};

export type ManifestAsset = {
  asset_id: string;
  filename: string;
  format: OutputFormat;
  mime_type: string;
  width: number;
  height: number;
  size_bytes: number;
  quality: number | string | null;
  transparency: string;
  upscaled: boolean;
};

export type ManifestPackage = {
  filename: string;
  size_bytes: number;
  entries: string[];
};

export type PublicManifest = {
  manifest_version: number;
  job_id: string;
  rule_version: string;
  template_version: string;
  source: ManifestSource;
  configuration: ManifestConfiguration;
  assets: ManifestAsset[];
  default_asset_id: string;
  warnings: Array<Record<string, unknown>>;
  package: ManifestPackage | null;
  completed_at: string | null;
  expires_at: string | null;
};

export type CodePreviewInput = {
  asset_path: string;
  alt_text: string;
  decorative: boolean;
  sizes: string;
};

export type CodePreviewResponse = {
  job_id: string;
  code: Record<string, string>;
};

export type DownloadResponse = {
  url: string;
  filename: string;
  expires_at: string;
};

type RequestOptions = RequestInit & {
  idempotencyKey?: string;
};

export async function createSession(): Promise<{ session_expires_at: string }> {
  return apiFetch("/session", { method: "POST" });
}

export async function getConfig(
  options: { signal?: AbortSignal } = {},
): Promise<AppConfig> {
  return apiFetch("/config", { signal: options.signal });
}

export async function getImageCount(
  options: { signal?: AbortSignal } = {},
): Promise<ImageCount> {
  return apiFetch("/stats/images-processed", { signal: options.signal });
}

export async function createJob(
  data: CreateJobInput,
): Promise<CreateJobResponse> {
  const idempotencyKey = crypto.randomUUID();
  try {
    return await apiFetch("/jobs", {
      method: "POST",
      idempotencyKey,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      await createSession();
      return apiFetch("/jobs", {
        method: "POST",
        idempotencyKey,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });
    }
    throw error;
  }
}

export function uploadSource(
  jobId: string,
  file: File,
  options: {
    onProgress?: (progress: {
      percent: number | null;
      loaded: number;
      total: number | null;
    }) => void;
    signal?: AbortSignal;
  } = {},
): Promise<UploadSourceResponse> {
  return new Promise((resolve, reject) => {
    const formData = new FormData();
    formData.append("file", file);

    const request = new XMLHttpRequest();
    request.open(
      "POST",
      `${API_BASE_URL}/jobs/${encodeURIComponent(jobId)}/source`,
    );
    request.withCredentials = true;

    request.upload.onprogress = (event) => {
      if (!options.onProgress) {
        return;
      }
      const total = event.lengthComputable ? event.total : null;
      options.onProgress({
        loaded: event.loaded,
        total,
        percent: total ? Math.round((event.loaded / total) * 100) : null,
      });
    };

    request.onload = () => {
      const body = parseJson(request.responseText);
      if (request.status >= 200 && request.status < 300) {
        resolve(body as UploadSourceResponse);
        return;
      }
      reject(toApiError(request.status, body));
    };

    request.onerror = () => {
      reject(new ApiError("Upload did not finish.", 0));
    };

    request.onabort = () => {
      reject(new DOMException("Upload aborted", "AbortError"));
    };

    options.signal?.addEventListener(
      "abort",
      () => {
        request.abort();
      },
      { once: true },
    );

    request.send(formData);
  });
}

export async function getJobStatus(
  jobId: string,
  options: { signal?: AbortSignal } = {},
): Promise<JobStatus> {
  return apiFetch(`/jobs/${encodeURIComponent(jobId)}`, {
    signal: options.signal,
  });
}

export function getJobEventsUrl(jobId: string): string {
  return `${API_BASE_URL}/jobs/${encodeURIComponent(jobId)}/events`;
}

export async function submitConversion(
  jobId: string,
  data: SubmitConversionInput,
): Promise<SubmitConversionResponse> {
  return apiFetch(`/jobs/${encodeURIComponent(jobId)}/conversion`, {
    method: "POST",
    idempotencyKey: crypto.randomUUID(),
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}

export async function cancelJob(jobId: string): Promise<CancelJobResponse> {
  return apiFetch(`/jobs/${encodeURIComponent(jobId)}/cancel`, {
    method: "POST",
  });
}

export async function retryJob(jobId: string): Promise<RetryJobResponse> {
  return apiFetch(`/jobs/${encodeURIComponent(jobId)}/retry`, {
    method: "POST",
    idempotencyKey: crypto.randomUUID(),
  });
}

export async function getManifest(
  jobId: string,
  options: { signal?: AbortSignal } = {},
): Promise<PublicManifest> {
  return apiFetch(`/jobs/${encodeURIComponent(jobId)}/manifest`, {
    signal: options.signal,
  });
}

export async function renderCodePreview(
  jobId: string,
  data: CodePreviewInput,
  options: { signal?: AbortSignal } = {},
): Promise<CodePreviewResponse> {
  return apiFetch(`/jobs/${encodeURIComponent(jobId)}/code`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
    signal: options.signal,
  });
}

export async function requestDownload(
  jobId: string,
  request:
    | { kind: "package"; asset_id?: never }
    | { kind: "asset"; asset_id: string },
): Promise<DownloadResponse> {
  return apiFetch(`/jobs/${encodeURIComponent(jobId)}/downloads`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
}

async function apiFetch<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.idempotencyKey) {
    headers.set("Idempotency-Key", options.idempotencyKey);
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
    credentials: "include",
  });
  const body = await readBody(response);
  if (!response.ok) {
    throw toApiError(response.status, body);
  }
  return body as T;
}

async function readBody(response: Response): Promise<unknown> {
  const text = await response.text();
  return parseJson(text);
}

function parseJson(text: string): unknown {
  if (!text) {
    return {};
  }
  try {
    return JSON.parse(text);
  } catch {
    return {};
  }
}

function toApiError(status: number, body: unknown): ApiError {
  const problem = isProblem(body) ? body : undefined;
  return new ApiError(problem?.detail || "Request failed.", status, problem);
}

function isProblem(value: unknown): value is ApiProblem {
  return Boolean(value && typeof value === "object");
}
