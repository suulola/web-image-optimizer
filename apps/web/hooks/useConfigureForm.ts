"use client";

import { useEffect, useState, type RefObject } from "react";

import { SECTION_ORDER } from "@/components/configure/constants";
import type {
  AppConfig,
  ImageRole,
  OutputFormat,
  SourceAnalysis,
  SourceRecommendations,
} from "@/lib/api";
import {
  blockingIssues,
  classificationLabel,
  createDefaultValues,
  defaultSizes,
  hasTransparency,
  QUALITY_PRESETS,
  resetAutosave,
  restoreValues,
  ROLE_OPTIONS,
  saveValues,
  setQualityPreset,
  validateConfiguration,
  variantCount,
  type ConfigureValues,
  type QualityPreset,
  type SectionKey,
  type ValidationIssue,
} from "@/lib/configure";

type UseConfigureFormInput = {
  config: AppConfig;
  errorSummaryRef: RefObject<HTMLDivElement | null>;
  jobId: string;
  recommendations: SourceRecommendations;
  sectionRefs: RefObject<Record<SectionKey, HTMLElement | null>>;
  source: SourceAnalysis;
};

export type RestoreNotice = {
  corrections: string[];
} | null;

export function useConfigureForm({
  config,
  errorSummaryRef,
  jobId,
  recommendations,
  sectionRefs,
  source,
}: UseConfigureFormInput) {
  const storageKey = `web-image-optimizer:configure:${jobId}`;
  const [initialState] = useState(() => {
    const initialDefaults = createDefaultValues(
      source,
      recommendations,
      config,
    );
    const restored = restoreValues(storageKey, initialDefaults, source, config);
    return {
      defaults: initialDefaults,
      expanded: new Set<SectionKey>(
        restored ? ["formats", "widths"] : ["formats"],
      ),
      restoreNotice: restored ? { corrections: restored.corrections } : null,
      values: restored?.values ?? initialDefaults,
    };
  });
  const [values, setValues] = useState<ConfigureValues>(initialState.values);
  const [defaults] = useState<ConfigureValues>(initialState.defaults);
  const [restoreNotice, setRestoreNotice] = useState<RestoreNotice>(
    initialState.restoreNotice,
  );
  const [expanded, setExpanded] = useState<Set<SectionKey>>(
    initialState.expanded,
  );
  const [customWidth, setCustomWidth] = useState("");
  const [customWidthError, setCustomWidthError] = useState("");
  const [pendingUpscaleWidth, setPendingUpscaleWidth] = useState<number | null>(
    null,
  );
  const [submitError, setSubmitError] = useState<ValidationIssue | null>(null);
  const [hasUserChanges, setHasUserChanges] = useState(false);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      saveValues(storageKey, values, source);
    }, 500);
    return () => window.clearTimeout(timer);
  }, [storageKey, source, values]);

  const issues = [
    ...validateConfiguration(values, source, recommendations, config),
    ...(submitError ? [submitError] : []),
  ];
  const errors = blockingIssues(issues);
  const availableSections = availableSectionSet(issues);
  const activeSection = firstIncompleteSection(issues);
  const summaries = sectionSummaries(values, source, recommendations, config);
  const selectedVariantCount = variantCount(values);
  const upscaledWidths = values.widths.filter(
    (width) => width > (source.source_width || 0),
  );

  function updateValues(
    updater: (current: ConfigureValues) => ConfigureValues,
  ) {
    setValues((current) => {
      const next = updater(current);
      setHasUserChanges(true);
      setSubmitError(null);
      return next;
    });
  }

  function setSectionExpanded(section: SectionKey, open: boolean) {
    setExpanded((current) => {
      const next = new Set(current);
      if (open) {
        next.add(section);
      } else {
        next.delete(section);
      }
      return next;
    });
  }

  function continueTo(section: SectionKey) {
    const sectionHasBlockingIssue = issuesFor(section, issues).some(
      (issue) => issue.severity === "error",
    );
    if (sectionHasBlockingIssue) {
      setExpanded(new Set([section]));
      window.setTimeout(
        () => sectionRefs.current[section]?.focus({ preventScroll: true }),
        0,
      );
      return;
    }

    const nextSection = SECTION_ORDER[SECTION_ORDER.indexOf(section) + 1];
    if (!nextSection) {
      return;
    }
    setExpanded(new Set([nextSection]));
    window.setTimeout(
      () => sectionRefs.current[nextSection]?.focus({ preventScroll: true }),
      0,
    );
  }

  function resetToDefaults() {
    setValues(defaults);
    setRestoreNotice(null);
    setHasUserChanges(false);
    setSubmitError(null);
    resetAutosave(storageKey);
    setExpanded(new Set(["formats"]));
  }

  function editSectionFromReview() {
    const targetSection =
      issues.find(
        (issue) => issue.section !== "review" && issue.severity !== "info",
      )?.section ?? "formats";
    setExpanded(new Set([targetSection]));
    window.setTimeout(() => {
      const target = sectionRefs.current[targetSection];
      target?.focus({ preventScroll: true });
      target?.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 0);
  }

  function clearAutosave() {
    resetAutosave(storageKey);
  }

  function toggleFormat(format: OutputFormat) {
    updateValues((current) => {
      const selected = current.formats.includes(format);
      const formats = selected
        ? current.formats.filter((item) => item !== format)
        : sortFormats([...current.formats, format]);
      return {
        ...current,
        formats,
        jpegBackgroundConfirmed:
          format === "jpeg" && selected
            ? false
            : current.jpegBackgroundConfirmed,
      };
    });
  }

  function toggleWidth(width: number) {
    updateValues((current) => {
      const selected = current.widths.includes(width);
      const widths = selected
        ? current.widths.filter((item) => item !== width)
        : sortNumbers([...current.widths, width]);
      return {
        ...current,
        widths,
        sizes:
          current.sizesEdited || widths.length === 0
            ? current.sizes
            : defaultSizes(current.imageRole, Math.max(...widths)),
        confirmedUpscaledWidths: current.confirmedUpscaledWidths.filter(
          (item) => !selected || item !== width,
        ),
      };
    });
  }

  function requestCustomWidth() {
    const parsed = Number(customWidth);
    setCustomWidthError("");
    if (!Number.isInteger(parsed) || parsed < 1) {
      setCustomWidthError("Enter a positive whole-pixel width.");
      return;
    }
    if (parsed > config.limits.max_width) {
      setCustomWidthError(
        `Widths must be ${new Intl.NumberFormat("en-US").format(
          config.limits.max_width,
        )}px or smaller.`,
      );
      return;
    }
    if (parsed > (source.source_width || 0)) {
      setPendingUpscaleWidth(parsed);
      return;
    }
    addWidth(parsed, false);
  }

  function addWidth(width: number, confirmedUpscale: boolean) {
    updateValues((current) => {
      const widths = sortNumbers([...current.widths, width]);
      return {
        ...current,
        widths,
        sizes: current.sizesEdited
          ? current.sizes
          : defaultSizes(current.imageRole, Math.max(...widths)),
        confirmedUpscaledWidths: confirmedUpscale
          ? sortNumbers([...current.confirmedUpscaledWidths, width])
          : current.confirmedUpscaledWidths,
      };
    });
    setCustomWidth("");
    setPendingUpscaleWidth(null);
  }

  function setImageRole(imageRole: ImageRole) {
    updateValues((current) => ({
      ...current,
      imageRole,
      sizes: current.sizesEdited
        ? current.sizes
        : defaultSizes(imageRole, Math.max(...current.widths)),
      includePreload: imageRole === "hero_lcp" ? current.includePreload : false,
    }));
  }

  function setSizes(sizes: string) {
    updateValues((current) => ({ ...current, sizes, sizesEdited: true }));
  }

  function validateForSubmit(): ValidationIssue[] {
    const currentIssues = validateConfiguration(
      values,
      source,
      recommendations,
      config,
    );
    const blocking = blockingIssues(currentIssues);
    if (blocking.length) {
      openSectionsFor(blocking);
      window.setTimeout(() => errorSummaryRef.current?.focus(), 0);
    }
    return blocking;
  }

  function openSectionsFor(sectionIssues: ValidationIssue[]) {
    setExpanded((current) => {
      const next = new Set(current);
      sectionIssues.forEach((issue) => next.add(issue.section));
      return next;
    });
  }

  return {
    activeSection,
    addWidth,
    availableSections,
    clearAutosave,
    continueTo,
    customWidth,
    customWidthError,
    errors,
    errorSummaryRef,
    editSectionFromReview,
    expanded,
    hasUserChanges,
    issues,
    openSectionsFor,
    pendingUpscaleWidth,
    requestCustomWidth,
    resetToDefaults,
    restoreNotice,
    selectedVariantCount,
    setCustomWidth,
    setImageRole,
    setPendingUpscaleWidth,
    setQualityPreset: (preset: QualityPreset) =>
      updateValues((current) => setQualityPreset(current, preset)),
    setSectionExpanded,
    setSizes,
    setSubmitError,
    summaries,
    toggleFormat,
    toggleWidth,
    updateValues,
    upscaledWidths,
    validateForSubmit,
    values,
  };
}

function availableSectionSet(issues: ValidationIssue[]): Set<SectionKey> {
  const available = new Set<SectionKey>(["formats"]);
  for (const section of SECTION_ORDER) {
    available.add(section);
    if (
      issuesFor(section, issues).some((issue) => issue.severity === "error")
    ) {
      break;
    }
  }
  return available;
}

function firstIncompleteSection(issues: ValidationIssue[]): SectionKey {
  return (
    SECTION_ORDER.find((section) =>
      issuesFor(section, issues).some((issue) => issue.severity === "error"),
    ) ?? "review"
  );
}

export function sectionState(
  section: SectionKey,
  activeSection: SectionKey,
  issues: ValidationIssue[],
): string {
  const ownIssues = issuesFor(section, issues);
  if (ownIssues.some((issue) => issue.severity === "error")) {
    return "error";
  }
  if (ownIssues.some((issue) => issue.severity === "warning")) {
    return "warning";
  }
  return section === activeSection ? "current" : "complete";
}

export function issuesFor(
  section: SectionKey,
  issues: ValidationIssue[],
): ValidationIssue[] {
  return issues.filter((issue) => issue.section === section);
}

function sectionSummaries(
  values: ConfigureValues,
  source: SourceAnalysis,
  recommendations: SourceRecommendations,
  config: AppConfig,
): Record<SectionKey, string> {
  const count = variantCount(values);
  return {
    formats: `${formatList(values.formats)} selected`,
    widths: `${values.widths.map((width) => `${width}px`).join(", ")} · ${count} generated assets`,
    quality: `${QUALITY_PRESETS[values.qualityPreset].label} quality · Metadata removed`,
    role: `${ROLE_OPTIONS[values.imageRole].label} · ${
      ROLE_OPTIONS[values.imageRole].preview
    }`,
    code: `${values.assetPath} path · ${
      values.decorative || values.altText.trim()
        ? "Alt text set"
        : "Alt text needs review"
    }`,
    review: `${count}/${config.limits.max_variants} assets · ${classificationLabel(
      recommendations,
    )} · ${hasTransparency(source) ? "Transparency detected" : "Opaque source"}`,
  };
}

export function sortFormats(formats: OutputFormat[]): OutputFormat[] {
  const order: OutputFormat[] = ["avif", "webp", "jpeg", "png"];
  return order.filter((format) => formats.includes(format));
}

export function sortNumbers(widths: number[]): number[] {
  return Array.from(new Set(widths)).sort((a, b) => a - b);
}

export function formatList(formats: string[]): string {
  if (!formats.length) {
    return "None";
  }
  if (formats.length === 1) {
    return formats[0].toUpperCase();
  }
  return `${formats
    .slice(0, -1)
    .map((format) => format.toUpperCase())
    .join(", ")} and ${formats.at(-1)?.toUpperCase()}`;
}
