"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { CodePreferencesSection } from "@/components/configure/CodePreferencesSection";
import {
  ConfigureConfirmationDialog,
  type ConfigureConfirmationAction,
} from "@/components/configure/ConfigureConfirmationDialog";
import {
  ConfigureSection,
  ErrorSummary,
} from "@/components/configure/ConfigureSection";
import {
  SECTION_ORDER,
  SECTION_NEXT_ACTION_LABELS,
  SECTION_PURPOSES,
  SECTION_TITLES,
} from "@/components/configure/constants";
import { FormatSection } from "@/components/configure/FormatSection";
import { QualitySection } from "@/components/configure/QualitySection";
import { ReviewSection } from "@/components/configure/ReviewSection";
import { RoleSection } from "@/components/configure/RoleSection";
import {
  LiveSummary,
  SourceSummary,
} from "@/components/configure/SourceSummary";
import { UpscaleDialog } from "@/components/configure/UpscaleDialog";
import { WidthSection } from "@/components/configure/WidthSection";
import {
  useConfigureForm,
  issuesFor,
  sectionState,
} from "@/hooks/useConfigureForm";
import { useConfigureJob } from "@/hooks/useConfigureJob";
import {
  ApiError,
  API_BASE_URL,
  type AppConfig,
  type JobStatus,
} from "@/lib/api";
import {
  sectionFromServerField,
  toSubmitPayload,
  type SectionKey,
  type ValidationIssue,
} from "@/lib/configure";

export function ConfigurePage({ jobId }: { jobId: string }) {
  const router = useRouter();
  const { config, conversionMutation, error, isError, isLoading, status } =
    useConfigureJob(jobId);

  useEffect(() => {
    if (
      error instanceof ApiError &&
      (error.status === 401 || error.status === 404)
    ) {
      router.replace(`/jobs/${jobId}/error`);
      return;
    }
    if (!status) {
      return;
    }
    if (
      status.state === "queued" ||
      status.state === "processing" ||
      status.state === "packaging"
    ) {
      router.replace(`/jobs/${jobId}/processing`);
      return;
    }
    if (status.state === "completed") {
      router.replace(`/jobs/${jobId}/results`);
      return;
    }
    if (
      status.state === "failed" ||
      status.state === "cancelled" ||
      status.state === "expired"
    ) {
      router.replace(`/jobs/${jobId}/error`);
      return;
    }
    if (status.state === "analyzing") {
      router.replace("/");
    }
  }, [error, jobId, router, status]);

  if (isLoading) {
    return (
      <ConfigureMessage
        eyebrow="Configure"
        title="Loading image settings…"
        message="Fetching the analyzed source and recommendations."
      />
    );
  }

  if (isError) {
    return (
      <ConfigureMessage
        eyebrow="Configure"
        title="Could not load this configuration."
        message={
          error instanceof ApiError && error.status === 401
            ? "This browser no longer has access to the job. Upload the image again."
            : "Refresh the page or return to upload."
        }
        actionLabel="Upload another image"
      />
    );
  }

  if (!config || !status) {
    return (
      <ConfigureMessage
        eyebrow="Configure"
        title="Could not load this configuration."
        message="Refresh the page or return to upload."
        actionLabel="Upload another image"
      />
    );
  }

  if (status.state !== "ready_for_configuration") {
    return (
      <ConfigureMessage
        eyebrow="Configure"
        title="This job is not ready to configure."
        message={
          "message" in status && status.message
            ? status.message
            : "Upload a new image or return to the current job state."
        }
        actionLabel="Upload another image"
      />
    );
  }

  return (
    <ConfigureReadyPage
      key={jobId}
      config={config}
      conversionMutation={conversionMutation}
      jobId={jobId}
      status={status}
    />
  );
}

function ConfigureReadyPage({
  config,
  conversionMutation,
  jobId,
  status,
}: {
  config: AppConfig;
  conversionMutation: ReturnType<typeof useConfigureJob>["conversionMutation"];
  jobId: string;
  status: Extract<JobStatus, { state: "ready_for_configuration" }>;
}) {
  const router = useRouter();
  const errorSummaryRef = useRef<HTMLDivElement | null>(null);
  const [confirmationAction, setConfirmationAction] =
    useState<ConfigureConfirmationAction | null>(null);
  const sectionRefs = useRef<Record<SectionKey, HTMLElement | null>>({
    formats: null,
    widths: null,
    quality: null,
    role: null,
    code: null,
    review: null,
  });
  const form = useConfigureForm({
    config,
    errorSummaryRef,
    jobId,
    recommendations: status.recommendations,
    sectionRefs,
    source: status.source,
  });

  function chooseDifferentImage() {
    router.push("/");
  }

  function requestConvertImage() {
    const blocking = form.validateForSubmit();
    if (blocking.length) {
      return;
    }
    setConfirmationAction("convert");
  }

  async function convertImage() {
    const blocking = form.validateForSubmit();
    if (blocking.length) {
      return;
    }
    try {
      await conversionMutation.mutateAsync(
        toSubmitPayload(form.values, config, status.source),
      );
      form.clearAutosave();
      router.push(`/jobs/${jobId}/processing`);
    } catch (error) {
      const serverIssue = serverIssueFromError(error);
      form.setSubmitError(serverIssue);
      form.openSectionsFor([serverIssue]);
      window.setTimeout(() => errorSummaryRef.current?.focus(), 0);
    }
  }

  function confirmAction(action: ConfigureConfirmationAction) {
    setConfirmationAction(null);
    if (action === "reset") {
      form.resetToDefaults();
      return;
    }
    if (action === "choose-different") {
      chooseDifferentImage();
      return;
    }
    void convertImage();
  }

  return (
    <main className="configure-shell">
      <header className="configure-header">
        <div className="configure-header-actions">
          <Link href="/" className="configure-back-link">
            ← Upload
          </Link>
          <button
            type="button"
            className="button-secondary configure-reset-action"
            onClick={() => setConfirmationAction("reset")}
          >
            Reset to defaults
          </button>
        </div>
        <div className="configure-header-copy">
          <p className="eyebrow">Configure</p>
          <h1>Configure your image pack</h1>
          <p>
            Recommended settings are selected. Review or adjust them before
            conversion.
          </p>
        </div>
      </header>

      {form.restoreNotice ? (
        <section className="configure-notice" aria-label="Restored settings">
          <p className="font-semibold">Settings restored from this device.</p>
          {form.restoreNotice.corrections.length ? (
            <p>{form.restoreNotice.corrections.join(" ")}</p>
          ) : (
            <p>Compatible preferences were restored for this source.</p>
          )}
        </section>
      ) : null}

      <div className="configure-layout">
        <aside className="configure-sidebar" aria-label="Source summary">
          <SourceSummary
            previewHref={`${API_BASE_URL.replace("/api/v1", "")}${status.preview.href}`}
            source={status.source}
            recommendations={status.recommendations}
            values={form.values}
            onChooseDifferent={() => setConfirmationAction("choose-different")}
          />
          <LiveSummary
            values={form.values}
            source={status.source}
            issues={form.issues}
            variantCount={form.selectedVariantCount}
          />
        </aside>

        <section className="configure-main" aria-label="Configuration sections">
          {form.errors.length ? (
            <ErrorSummary summaryRef={errorSummaryRef} issues={form.errors} />
          ) : null}

          {SECTION_ORDER.map((section, index) => (
            <ConfigureSection
              key={section}
              available={form.availableSections.has(section)}
              expanded={form.expanded.has(section)}
              index={index + 1}
              issues={issuesFor(section, form.issues)}
              section={section}
              state={sectionState(section, form.activeSection, form.issues)}
              summary={form.summaries[section]}
              title={SECTION_TITLES[section]}
              purpose={SECTION_PURPOSES[section]}
              ref={(node) => {
                sectionRefs.current[section] = node;
              }}
              onToggle={(open) => form.setSectionExpanded(section, open)}
            >
              {section === "formats" ? (
                <FormatSection
                  continueLabel={SECTION_NEXT_ACTION_LABELS.formats ?? "Next"}
                  recommendations={status.recommendations}
                  source={status.source}
                  values={form.values}
                  onContinue={() => form.continueTo("formats")}
                  onToggleFormat={form.toggleFormat}
                  onUpdateValues={form.updateValues}
                />
              ) : null}
              {section === "widths" ? (
                <WidthSection
                  config={config}
                  continueLabel={SECTION_NEXT_ACTION_LABELS.widths ?? "Next"}
                  customWidth={form.customWidth}
                  customWidthError={form.customWidthError}
                  recommendations={status.recommendations}
                  selectedVariantCount={form.selectedVariantCount}
                  source={status.source}
                  values={form.values}
                  onContinue={() => form.continueTo("widths")}
                  onCustomWidthChange={form.setCustomWidth}
                  onRequestCustomWidth={form.requestCustomWidth}
                  onToggleWidth={form.toggleWidth}
                />
              ) : null}
              {section === "quality" ? (
                <QualitySection
                  continueLabel={SECTION_NEXT_ACTION_LABELS.quality ?? "Next"}
                  values={form.values}
                  onContinue={() => form.continueTo("quality")}
                  onPresetChange={form.setQualityPreset}
                  onUpdateValues={form.updateValues}
                />
              ) : null}
              {section === "role" ? (
                <RoleSection
                  continueLabel={SECTION_NEXT_ACTION_LABELS.role ?? "Next"}
                  values={form.values}
                  onContinue={() => form.continueTo("role")}
                  onRoleChange={form.setImageRole}
                  onUpdateValues={form.updateValues}
                />
              ) : null}
              {section === "code" ? (
                <CodePreferencesSection
                  continueLabel={SECTION_NEXT_ACTION_LABELS.code ?? "Next"}
                  values={form.values}
                  onContinue={() => form.continueTo("code")}
                  onSizesChange={form.setSizes}
                  onUpdateValues={form.updateValues}
                />
              ) : null}
              {section === "review" ? (
                <ReviewSection
                  isSubmitting={conversionMutation.isPending}
                  issues={form.issues}
                  recommendations={status.recommendations}
                  source={status.source}
                  upscaledWidths={form.upscaledWidths}
                  values={form.values}
                  variantCount={form.selectedVariantCount}
                  onChooseDifferent={() =>
                    setConfirmationAction("choose-different")
                  }
                  onConvert={requestConvertImage}
                  onEditSection={form.editSectionFromReview}
                  onReset={() => setConfirmationAction("reset")}
                />
              ) : null}
            </ConfigureSection>
          ))}
        </section>
      </div>

      <UpscaleDialog
        width={form.pendingUpscaleWidth}
        sourceWidth={status.source.source_width || 0}
        onCancel={() => form.setPendingUpscaleWidth(null)}
        onConfirm={(width) => form.addWidth(width, true)}
      />
      <ConfigureConfirmationDialog
        action={confirmationAction}
        isSubmitting={conversionMutation.isPending}
        onCancel={() => setConfirmationAction(null)}
        onConfirm={confirmAction}
      />
    </main>
  );
}

function ConfigureMessage({
  actionLabel,
  eyebrow,
  message,
  title,
}: {
  actionLabel?: string;
  eyebrow: string;
  message: string;
  title: string;
}) {
  return (
    <main className="configure-shell">
      <div
        className={actionLabel ? "configure-error-card" : "configure-loading"}
      >
        <p className="eyebrow">{eyebrow}</p>
        <h1>{title}</h1>
        <p>{message}</p>
        {actionLabel ? (
          <Link href="/" className="button-primary px-5 py-3 text-sm">
            {actionLabel}
          </Link>
        ) : null}
      </div>
    </main>
  );
}

function serverIssueFromError(error: unknown): ValidationIssue {
  if (error instanceof ApiError) {
    return {
      section: sectionFromServerField(error.problem?.field),
      severity: "error",
      field: error.problem?.field,
      message: error.problem?.detail || error.message,
    };
  }
  return {
    section: "review",
    severity: "error",
    message: "Conversion could not start. Try again.",
  };
}
