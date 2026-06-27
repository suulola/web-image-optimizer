import type {
  CodePreviewInput,
  ManifestAsset,
  PublicManifest,
} from "@/lib/api";

export type SavingsTone = "smaller" | "same" | "larger";

export type SavingsSummary = {
  label: string;
  tone: SavingsTone;
  percent: number;
};

export type ResultMetric = {
  label: string;
  value: string;
};

export type CodeTabKey = "html" | "react" | "nextjs" | "tailwind";

export type CodeTab = {
  key: CodeTabKey;
  label: string;
  description: string;
  caveat: string;
  code: string;
  disabled: boolean;
};

export const CODE_TAB_ORDER: CodeTabKey[] = [
  "html",
  "react",
  "nextjs",
  "tailwind",
];

export function initialCodeInput(manifest: PublicManifest): CodePreviewInput {
  return {
    asset_path: manifest.configuration.asset_path || "/images/",
    alt_text: manifest.configuration.alt_text || "",
    decorative: manifest.configuration.decorative,
    sizes: manifest.configuration.sizes,
  };
}

export function resultSummary(manifest: PublicManifest): string {
  const formatCount = new Set(manifest.assets.map((asset) => asset.format))
    .size;
  return `${manifest.assets.length} assets generated in ${formatCount} ${formatCount === 1 ? "format" : "formats"}`;
}

export function resultMetrics(manifest: PublicManifest): ResultMetric[] {
  const generatedBytes = manifest.assets.reduce(
    (total, asset) => total + asset.size_bytes,
    0,
  );
  return [
    {
      label: "Original source",
      value: formatBytesPrecise(manifest.source.size_bytes),
    },
    {
      label: "Generated images",
      value: formatBytesPrecise(generatedBytes),
    },
    {
      label: "ZIP package",
      value: manifest.package
        ? formatBytesPrecise(manifest.package.size_bytes)
        : "Unavailable",
    },
    {
      label: "Assets",
      value: String(manifest.assets.length),
    },
    {
      label: "Formats",
      value: manifest.configuration.formats
        .map((format) => format.toUpperCase())
        .join(", "),
    },
    {
      label: "Widths",
      value: manifest.configuration.widths
        .map((width) => `${formatNumber(width)}px`)
        .join(", "),
    },
  ];
}

export function savingsForAsset(
  sourceBytes: number,
  outputBytes: number,
): SavingsSummary {
  if (sourceBytes <= 0) {
    return { label: "Unknown", tone: "same", percent: 0 };
  }
  const change = ((sourceBytes - outputBytes) / sourceBytes) * 100;
  const rounded = Math.round(Math.abs(change));
  if (rounded === 0) {
    return { label: "About the same size", tone: "same", percent: 0 };
  }
  if (change > 0) {
    return { label: `${rounded}% smaller`, tone: "smaller", percent: rounded };
  }
  return { label: `${rounded}% larger`, tone: "larger", percent: rounded };
}

export function smallestAssetIdsByWidth(assets: ManifestAsset[]): Set<string> {
  const smallest = new Map<number, ManifestAsset>();
  for (const asset of assets) {
    const current = smallest.get(asset.width);
    if (!current || asset.size_bytes < current.size_bytes) {
      smallest.set(asset.width, asset);
    }
  }
  return new Set([...smallest.values()].map((asset) => asset.asset_id));
}

export function groupedAssetsByWidth(
  assets: ManifestAsset[],
): Array<[number, ManifestAsset[]]> {
  const groups = new Map<number, ManifestAsset[]>();
  for (const asset of assets) {
    groups.set(asset.width, [...(groups.get(asset.width) || []), asset]);
  }
  return [...groups.entries()]
    .sort(([first], [second]) => first - second)
    .map(([width, group]) => [
      width,
      group.sort((first, second) => first.format.localeCompare(second.format)),
    ]);
}

export function resultWarnings(manifest: PublicManifest): string[] {
  const warnings = manifest.warnings
    .map((warning) => warningMessage(warning))
    .filter((message): message is string => Boolean(message));
  const derived = [
    manifest.assets.some((asset) => asset.transparency === "flattened")
      ? "Transparency was flattened for one or more generated files."
      : null,
    manifest.assets.some((asset) => asset.upscaled)
      ? "One or more outputs were upscaled. Upscaling adds pixels but not real detail."
      : null,
    manifest.assets.some(
      (asset) =>
        savingsForAsset(manifest.source.size_bytes, asset.size_bytes).tone ===
        "larger",
    )
      ? "One or more generated files are larger than the source."
      : null,
    manifest.configuration.widths.length === 1
      ? "This is a single-width package, so responsive image benefits are limited."
      : null,
  ].filter((message): message is string => Boolean(message));
  return [...new Set([...warnings, ...derived])];
}

export function codeTabs(code: Record<string, string> | undefined): CodeTab[] {
  const html = joinAvailable([
    code?.["picture.html"],
    code?.["responsive-img.html"],
    code?.["preload.html"],
  ]);
  const tailwind = joinAvailable([
    code?.["tailwind-picture.html"],
    code?.["tailwind-picture.tsx"],
  ]);
  return [
    {
      key: "html",
      label: "HTML",
      description:
        "Use this for direct static delivery with standard HTML markup.",
      caveat:
        "Use the picture example only when multiple formats were generated.",
      code: html,
      disabled: !html,
    },
    {
      key: "react",
      label: "React",
      description:
        "Use this reusable component in React apps that serve the generated files directly.",
      caveat:
        "Paths assume the files are copied under the selected asset path.",
      code: code?.["responsive-picture.tsx"] || "",
      disabled: !code?.["responsive-picture.tsx"],
    },
    {
      key: "nextjs",
      label: "Next.js",
      description:
        "Use this when you want Next.js Image layout behavior for the selected fallback asset.",
      caveat:
        "Next.js performs runtime optimization; generated static AVIF/WebP files are not automatically used as picture sources.",
      code: code?.["next-image.tsx"] || "",
      disabled: !code?.["next-image.tsx"],
    },
    {
      key: "tailwind",
      label: "Tailwind",
      description:
        "Use this when you want conservative Tailwind utility classes with the generated assets.",
      caveat:
        "Adapt layout classes to your project; no crop behavior is included.",
      code: tailwind,
      disabled: !tailwind,
    },
  ];
}

export function formatBytesPrecise(bytes: number): string {
  if (bytes < 1024) {
    return `${formatNumber(bytes)} B`;
  }
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(bytes < 10 * 1024 ? 1 : 0)} KB`;
  }
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

export function formatDateTime(value: string | null): string {
  if (!value) {
    return "Unavailable";
  }
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

export function formatNumber(value: number): string {
  return new Intl.NumberFormat(undefined).format(value);
}

export function triggerBrowserDownload(downloadUrl: string, filename: string) {
  const anchor = document.createElement("a");
  anchor.href = downloadUrl;
  anchor.download = filename;
  anchor.rel = "noopener";
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
}

function warningMessage(warning: Record<string, unknown>): string | null {
  const title = typeof warning.title === "string" ? warning.title : null;
  const message = typeof warning.message === "string" ? warning.message : null;
  if (title && message) {
    return `${title}: ${message}`;
  }
  return message || title;
}

function joinAvailable(snippets: Array<string | undefined>): string {
  return snippets.filter(Boolean).join("\n\n");
}
