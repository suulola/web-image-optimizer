import type {
  AppConfig,
  ImageRole,
  OutputFormat,
  SourceAnalysis,
  SourceRecommendations,
  SubmitConversionInput,
} from "@/lib/api";

export type QualityPreset = "smaller" | "balanced" | "higher";

export type ConfigureValues = {
  formats: OutputFormat[];
  widths: number[];
  qualityPreset: QualityPreset;
  quality: Record<"avif" | "webp" | "jpeg", number>;
  jpegBackground: string;
  jpegBackgroundConfirmed: boolean;
  confirmedUpscaledWidths: number[];
  imageRole: ImageRole;
  sizes: string;
  sizesEdited: boolean;
  assetPath: string;
  altText: string;
  decorative: boolean;
  includePreload: boolean;
  codeTargets: string[];
};

export type SectionKey =
  | "formats"
  | "widths"
  | "quality"
  | "role"
  | "code"
  | "review";

export type ValidationIssue = {
  section: SectionKey;
  severity: "error" | "warning" | "info";
  message: string;
  field?: string;
};

export type RestoredSettings = {
  values: ConfigureValues;
  corrections: string[];
};

type AutosavePayload = {
  schema_version: 1;
  source_signature: string;
  values: ConfigureValues;
};

const FORMAT_ORDER: OutputFormat[] = ["avif", "webp", "jpeg", "png"];
const LOSSY_FORMATS = ["avif", "webp", "jpeg"] as const;
const ROLE_DEFAULT: ImageRole = "below_fold";
const CODE_TARGETS = ["html", "react", "nextjs", "tailwind"];
const HEX_COLOR_PATTERN = /^#[0-9a-fA-F]{6}$/;

export const QUALITY_PRESETS: Record<
  QualityPreset,
  { label: string; quality: Record<"avif" | "webp" | "jpeg", number> }
> = {
  smaller: {
    label: "Smaller file",
    quality: { avif: 40, webp: 65, jpeg: 70 },
  },
  balanced: {
    label: "Balanced",
    quality: { avif: 50, webp: 75, jpeg: 80 },
  },
  higher: {
    label: "Higher quality",
    quality: { avif: 65, webp: 85, jpeg: 90 },
  },
};

export const FORMAT_DETAILS: Record<
  OutputFormat,
  {
    label: string;
    use: string;
    tradeoff: string;
    transparency: string;
  }
> = {
  avif: {
    label: "AVIF",
    use: "Usually smallest for photos.",
    tradeoff: "Slower to encode. Pair with a fallback.",
    transparency: "Supports transparency",
  },
  webp: {
    label: "WebP",
    use: "Strong compression and broad support.",
    tradeoff: "Handles transparency and general web delivery.",
    transparency: "Supports transparency",
  },
  jpeg: {
    label: "JPEG",
    use: "Universal photo compatibility.",
    tradeoff: "No transparency; poor fit for sharp text.",
    transparency: "No transparency",
  },
  png: {
    label: "PNG",
    use: "Lossless, sharp edges, transparency.",
    tradeoff: "Large for photos.",
    transparency: "Supports transparency",
  },
};

export const ROLE_OPTIONS: Record<
  ImageRole,
  { label: string; description: string; preview: string }
> = {
  hero_lcp: {
    label: "Hero or likely LCP",
    description: "Use for the primary image users see first.",
    preview: "Loads immediately · High fetch priority · Optional preload",
  },
  above_fold: {
    label: "Above the fold",
    description: "Use for visible content that is not the main LCP image.",
    preview: "Loads immediately · Normal priority",
  },
  below_fold: {
    label: "Below the fold",
    description: "Use for content that appears after scrolling.",
    preview: "Lazy loading · Async decoding",
  },
  logo_icon: {
    label: "Logo or icon",
    description: "Use for small identity or interface graphics.",
    preview: "Eager by default · Preserve transparency · Prefer original SVG",
  },
};

export function createDefaultValues(
  source: SourceAnalysis,
  recommendations: SourceRecommendations,
  config: AppConfig,
): ConfigureValues {
  const recommendedFormats = normalizeFormats(recommendations.formats);
  const recommendedWidths = normalizeWidths(
    recommendations.widths,
    config.limits.max_width,
  );
  const largestWidth = Math.max(...recommendedWidths, source.source_width || 1);

  return {
    formats: recommendedFormats.length ? recommendedFormats : ["webp"],
    widths: recommendedWidths.length
      ? recommendedWidths
      : [Math.max(1, source.source_width || 1)],
    qualityPreset: "balanced",
    quality: {
      ...QUALITY_PRESETS.balanced.quality,
      ...recommendations.quality,
    },
    jpegBackground: "#ffffff",
    jpegBackgroundConfirmed: false,
    confirmedUpscaledWidths: [],
    imageRole: ROLE_DEFAULT,
    sizes: defaultSizes(ROLE_DEFAULT, largestWidth),
    sizesEdited: false,
    assetPath: "/images/",
    altText: "",
    decorative: false,
    includePreload: false,
    codeTargets: CODE_TARGETS,
  };
}

export function sourceSignature(source: SourceAnalysis): string {
  return [
    source.display_filename || "image",
    source.source_format || "unknown",
    source.source_width || 0,
    source.source_height || 0,
    source.size_bytes || 0,
    Boolean(source.meaningful_transparency || source.has_alpha),
  ].join(":");
}

export function restoreValues(
  storageKey: string,
  defaults: ConfigureValues,
  source: SourceAnalysis,
  config: AppConfig,
): RestoredSettings | null {
  if (typeof window === "undefined") {
    return null;
  }
  try {
    const raw = window.localStorage.getItem(storageKey);
    if (!raw) {
      return null;
    }
    const parsed = JSON.parse(raw) as Partial<AutosavePayload>;
    if (
      parsed.schema_version !== 1 ||
      parsed.source_signature !== sourceSignature(source) ||
      !parsed.values
    ) {
      return null;
    }
    return sanitizeRestoredValues(parsed.values, defaults, source, config);
  } catch {
    return null;
  }
}

export function saveValues(
  storageKey: string,
  values: ConfigureValues,
  source: SourceAnalysis,
) {
  if (typeof window === "undefined") {
    return;
  }
  try {
    const payload: AutosavePayload = {
      schema_version: 1,
      source_signature: sourceSignature(source),
      values,
    };
    window.localStorage.setItem(storageKey, JSON.stringify(payload));
  } catch {
    // localStorage can be unavailable; the page remains functional.
  }
}

export function resetAutosave(storageKey: string) {
  if (typeof window === "undefined") {
    return;
  }
  try {
    window.localStorage.removeItem(storageKey);
  } catch {
    // No-op.
  }
}

export function setQualityPreset(
  values: ConfigureValues,
  preset: QualityPreset,
): ConfigureValues {
  return {
    ...values,
    qualityPreset: preset,
    quality: QUALITY_PRESETS[preset].quality,
  };
}

export function normalizeFormats(value: unknown): OutputFormat[] {
  const supported = new Set<OutputFormat>(FORMAT_ORDER);
  if (!Array.isArray(value)) {
    return [];
  }
  return FORMAT_ORDER.filter(
    (format) => value.includes(format) && supported.has(format),
  );
}

export function normalizeWidths(value: unknown, maxWidth: number): number[] {
  if (!Array.isArray(value)) {
    return [];
  }
  return Array.from(
    new Set(
      value
        .map((width) => Number(width))
        .filter(
          (width) => Number.isInteger(width) && width > 0 && width <= maxWidth,
        ),
    ),
  ).sort((a, b) => a - b);
}

export function calculateHeight(source: SourceAnalysis, width: number): number {
  const sourceWidth = source.source_width || 1;
  const sourceHeight = source.source_height || 1;
  return Math.max(1, Math.round((sourceHeight * width) / sourceWidth));
}

export function variantCount(values: ConfigureValues): number {
  return values.formats.length * values.widths.length;
}

export function defaultSizes(
  imageRole: ImageRole,
  largestWidth: number,
): string {
  if (imageRole === "logo_icon") {
    return `${largestWidth}px`;
  }
  return `(max-width: ${largestWidth}px) 100vw, ${largestWidth}px`;
}

export function hasTransparency(source: SourceAnalysis): boolean {
  return Boolean(source.meaningful_transparency || source.has_alpha);
}

export function isLikelyPhoto(recommendations: SourceRecommendations): boolean {
  return recommendations.classification === "likely_photograph";
}

export function isLikelyGraphic(
  recommendations: SourceRecommendations,
): boolean {
  return recommendations.classification === "likely_graphic";
}

export function classificationLabel(
  recommendations: SourceRecommendations,
): string {
  if (isLikelyPhoto(recommendations)) {
    return "Likely photograph";
  }
  if (isLikelyGraphic(recommendations)) {
    return "Likely graphic";
  }
  return "Classification uncertain";
}

export function validateConfiguration(
  values: ConfigureValues,
  source: SourceAnalysis,
  recommendations: SourceRecommendations,
  config: AppConfig,
): ValidationIssue[] {
  const issues: ValidationIssue[] = [];
  const count = variantCount(values);

  if (values.formats.length === 0) {
    issues.push({
      section: "formats",
      severity: "error",
      message: "Select at least one output format.",
    });
  }

  if (hasTransparency(source) && values.formats.includes("jpeg")) {
    if (!HEX_COLOR_PATTERN.test(values.jpegBackground)) {
      issues.push({
        section: "formats",
        field: "jpeg_background",
        severity: "error",
        message: "Enter a valid six-digit background color for JPEG.",
      });
    }
    if (!values.jpegBackgroundConfirmed) {
      issues.push({
        section: "formats",
        field: "jpeg_background_confirmed",
        severity: "error",
        message: "Confirm that JPEG should use the selected background color.",
      });
    }
  }

  if (isLikelyPhoto(recommendations) && values.formats.includes("png")) {
    issues.push({
      section: "formats",
      severity: "warning",
      message: "PNG will probably be larger for a photograph.",
    });
  }

  if (isLikelyGraphic(recommendations) && values.formats.includes("jpeg")) {
    issues.push({
      section: "formats",
      severity: "warning",
      message: "JPEG may introduce artifacts around text and sharp edges.",
    });
  }

  if (
    values.formats.length === 1 &&
    (values.formats[0] === "avif" || values.formats[0] === "webp")
  ) {
    issues.push({
      section: "formats",
      severity: "warning",
      message:
        "Modern-format-only delivery may need a fallback for your audience.",
    });
  }

  if (values.widths.length === 0) {
    issues.push({
      section: "widths",
      severity: "error",
      message: "Select at least one responsive width.",
    });
  }

  if (values.widths.length === 1) {
    issues.push({
      section: "widths",
      severity: "info",
      message: "With one width, srcset may offer limited benefit.",
    });
  }

  if (values.widths.length > config.limits.max_output_widths) {
    issues.push({
      section: "widths",
      severity: "error",
      message: `Use at most ${config.limits.max_output_widths} unique widths.`,
    });
  }

  if (values.widths.some((width) => width > config.limits.max_width)) {
    issues.push({
      section: "widths",
      severity: "error",
      message: `Widths must be ${config.limits.max_width}px or smaller.`,
    });
  }

  const unconfirmedUpscaled = values.widths.filter(
    (width) =>
      width > (source.source_width || 0) &&
      !values.confirmedUpscaledWidths.includes(width),
  );
  if (unconfirmedUpscaled.length) {
    issues.push({
      section: "widths",
      severity: "error",
      message: "Confirm every width larger than the source image.",
    });
  }

  if (count > config.limits.max_variants) {
    issues.push({
      section: "widths",
      severity: "error",
      message: `${count} generated assets exceeds the active limit of ${config.limits.max_variants}.`,
    });
  }

  for (const format of LOSSY_FORMATS) {
    const quality = values.quality[format];
    if (
      values.formats.includes(format) &&
      (!Number.isInteger(quality) || quality < 1 || quality > 100)
    ) {
      issues.push({
        section: "quality",
        field: `quality.${format}`,
        severity: "error",
        message: `${FORMAT_DETAILS[format].label} quality must be a whole number from 1 through 100.`,
      });
    }
  }

  if (!values.sizes.trim() || hasUnbalancedParentheses(values.sizes)) {
    issues.push({
      section: "code",
      field: "sizes",
      severity: "error",
      message: "Enter a valid sizes expression.",
    });
  }

  if (!values.assetPath.trim()) {
    issues.push({
      section: "code",
      field: "asset_path",
      severity: "error",
      message: "Enter an asset path prefix.",
    });
  }

  if (!values.decorative && !values.altText.trim()) {
    issues.push({
      section: "code",
      field: "alt_text",
      severity: "warning",
      message: "Alt text needs review if this image conveys information.",
    });
  }

  return issues;
}

export function blockingIssues(issues: ValidationIssue[]): ValidationIssue[] {
  return issues.filter((issue) => issue.severity === "error");
}

export function toSubmitPayload(
  values: ConfigureValues,
  config: AppConfig,
  source: SourceAnalysis,
): SubmitConversionInput {
  const quality = Object.fromEntries(
    LOSSY_FORMATS.filter((format) => values.formats.includes(format)).map(
      (format) => [format, values.quality[format]],
    ),
  );

  return {
    configuration_schema_version: config.configuration_schema_version,
    formats: values.formats,
    widths: values.widths,
    quality,
    jpeg_background:
      hasTransparency(source) && values.formats.includes("jpeg")
        ? values.jpegBackground
        : null,
    confirmed_upscaled_widths: values.confirmedUpscaledWidths.filter((width) =>
      values.widths.includes(width),
    ),
    image_role: values.imageRole,
    sizes: values.sizes,
    asset_path: values.assetPath,
    alt_text: values.decorative ? "" : values.altText,
    decorative: values.decorative,
    include_preload: values.imageRole === "hero_lcp" && values.includePreload,
    code_targets: values.codeTargets,
  };
}

function sanitizeRestoredValues(
  restored: ConfigureValues,
  defaults: ConfigureValues,
  source: SourceAnalysis,
  config: AppConfig,
): RestoredSettings {
  const corrections: string[] = [];
  const formats = normalizeFormats(restored.formats);
  const widths = normalizeWidths(
    restored.widths,
    config.limits.max_width,
  ).filter((width) => {
    const isUpscaled = width > (source.source_width || 0);
    if (isUpscaled) {
      corrections.push("Removed previously confirmed upscaled widths.");
    }
    return !isUpscaled;
  });

  const qualityPreset =
    restored.qualityPreset in QUALITY_PRESETS
      ? restored.qualityPreset
      : defaults.qualityPreset;
  const role =
    restored.imageRole in ROLE_OPTIONS
      ? restored.imageRole
      : defaults.imageRole;
  const sanitized: ConfigureValues = {
    ...defaults,
    formats: formats.length ? formats : defaults.formats,
    widths: widths.length ? widths : defaults.widths,
    qualityPreset,
    quality: {
      avif: safeQuality(restored.quality?.avif, defaults.quality.avif),
      webp: safeQuality(restored.quality?.webp, defaults.quality.webp),
      jpeg: safeQuality(restored.quality?.jpeg, defaults.quality.jpeg),
    },
    jpegBackground: HEX_COLOR_PATTERN.test(restored.jpegBackground)
      ? restored.jpegBackground
      : defaults.jpegBackground,
    jpegBackgroundConfirmed: false,
    confirmedUpscaledWidths: [],
    imageRole: role,
    sizes: restored.sizes?.trim() || defaults.sizes,
    sizesEdited: Boolean(restored.sizesEdited),
    assetPath: restored.assetPath?.trim() || defaults.assetPath,
    altText: restored.altText || "",
    decorative: Boolean(restored.decorative),
    includePreload: Boolean(restored.includePreload) && role === "hero_lcp",
    codeTargets: CODE_TARGETS,
  };

  if (hasTransparency(source) && sanitized.formats.includes("jpeg")) {
    corrections.push("JPEG background confirmation was reset for this source.");
  }

  return { values: sanitized, corrections: Array.from(new Set(corrections)) };
}

export function sectionFromServerField(field?: string): SectionKey {
  if (!field) {
    return "review";
  }
  if (field === "formats" || field.includes("jpeg")) {
    return "formats";
  }
  if (field.includes("width")) {
    return "widths";
  }
  if (field.startsWith("quality")) {
    return "quality";
  }
  if (
    field.includes("sizes") ||
    field.includes("asset") ||
    field.includes("alt")
  ) {
    return "code";
  }
  return "review";
}

function safeQuality(value: unknown, fallback: number): number {
  const quality = Number(value);
  return Number.isInteger(quality) && quality >= 1 && quality <= 100
    ? quality
    : fallback;
}

function hasUnbalancedParentheses(value: string): boolean {
  let balance = 0;
  for (const character of value) {
    if (character === "(") {
      balance += 1;
    }
    if (character === ")") {
      balance -= 1;
    }
    if (balance < 0) {
      return true;
    }
  }
  return balance !== 0;
}
