import { ApiError } from "@/lib/api";

export function messageForUploadFailure(error: unknown): [string, string] {
  if (isAbortError(error)) {
    return ["Upload cancelled.", "Choose another image when ready."];
  }
  if (error instanceof ApiError) {
    if (error.status === 401) {
      return ["Lost access to this job.", "Start a new upload."];
    }
    const category = error.problem?.code;
    return messageForFailureCategory(category, error.problem?.detail);
  }
  return ["Upload didn't finish", "Retry"];
}

export function messageForFailureCategory(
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

export function isAbortError(error: unknown): boolean {
  return error instanceof DOMException && error.name === "AbortError";
}
