import type { OutputFormat } from "@/lib/api";
import type { SectionKey } from "@/lib/configure";

export const SECTION_ORDER: SectionKey[] = [
  "formats",
  "widths",
  "quality",
  "role",
  "code",
  "review",
];

export const SECTION_TITLES: Record<SectionKey, string> = {
  formats: "Output formats",
  widths: "Responsive sizes",
  quality: "Quality and optimization",
  role: "Image role and loading",
  code: "Code preferences",
  review: "Review and convert",
};

export const SECTION_PURPOSES: Record<SectionKey, string> = {
  formats: "Choose the file types your website will serve.",
  widths:
    "Select responsive widths and keep the generated asset count practical.",
  quality: "Balance compression and visual quality for each lossy format.",
  role: "Tell the code generator how this image loads on the page.",
  code: "Set paths, sizes, and accessible text for generated examples.",
  review: "Confirm the final plan before conversion starts.",
};

export const SECTION_NEXT_ACTION_LABELS: Partial<Record<SectionKey, string>> = {
  formats: "Next: responsive sizes",
  widths: "Next: quality",
  quality: "Next: image role",
  role: "Next: code preferences",
  code: "Next: review and convert",
};

export const FORMAT_ORDER: OutputFormat[] = ["avif", "webp", "jpeg", "png"];
export const LOSSY_FORMATS: Array<"avif" | "webp" | "jpeg"> = [
  "avif",
  "webp",
  "jpeg",
];
