import type { AppConfig } from "@/lib/api";
import { formatBytes, formatNumber } from "@/lib/format";
import type { SelectedFile, UploadError } from "@/lib/upload-types";

const SUPPORTED_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);

export async function validateUploadFiles(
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
