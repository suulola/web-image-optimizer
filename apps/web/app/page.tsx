"use client";

import { PrivacyStatement } from "@/components/PrivacyStatement";
import { UploadZone } from "@/components/UploadZone";
import { useUploadIntake } from "@/hooks/useUploadIntake";
import { formatBytes, formatNumber } from "@/lib/format";

const OUTPUTS = [
  { label: "AVIF", className: "output-pill-avif" },
  { label: "WebP", className: "output-pill-webp" },
  { label: "JPEG", className: "output-pill-jpeg" },
  { label: "PNG", className: "output-pill-png" },
];

const STEPS = ["Upload", "Configure", "Process", "Download"];

export default function Home() {
  const upload = useUploadIntake();
  const processedCount =
    upload.counter === null
      ? "0 processed"
      : `${formatNumber(upload.counter)} processed`;

  return (
    <>
      <nav className="floating-nav" aria-label="Primary navigation">
        <div className="nav-brand">
          <span className="nav-brand-mark" aria-hidden="true">
            <LockIcon />
          </span>
          <span>Web Image Optimizer</span>
        </div>
        <a className="nav-link hidden sm:inline-flex" href="#how-it-works">
          How it works
        </a>
        <a className="nav-link hidden sm:inline-flex" href="/api/v1/docs">
          Docs
        </a>
        <div className="nav-counter" aria-label={`${processedCount} images`}>
          <span className="nav-counter-dot" aria-hidden="true" />
          <span>{processedCount}</span>
        </div>
      </nav>

      <main className="landing-grid">
        <section className="hero-panel">
          <p className="eyebrow-pill px-4 py-1.5">Responsive Image Packs</p>
          <h1 className="hero-title">
            Turn one image into
            <br />
            <em>every size</em> you need.
          </h1>
          <p className="hero-copy">
            AVIF, WebP, JPEG, PNG — fully optimized at every breakpoint, plus
            implementation code.
          </p>

          <section className="output-cluster" aria-labelledby="outputs-heading">
            <h2 id="outputs-heading" className="output-label">
              Outputs
            </h2>
            <div className="output-pill-row">
              {OUTPUTS.map((output) => (
                <span
                  key={output.label}
                  className={`output-pill ${output.className}`}
                >
                  {output.label}
                  <ArrowIcon />
                </span>
              ))}
              <span className="output-pill output-pill-zip">
                <DownloadIcon />
                ZIP Pack
              </span>
            </div>
          </section>

          <PrivacyStatement />
        </section>

        <section className="upload-column">
          {upload.configError ? (
            <div className="service-warning p-4">
              <p className="font-semibold">
                Upload is temporarily unavailable.
              </p>
              <p className="mt-1 text-sm">
                We could not load active service limits. Retry before selecting
                a file.
              </p>
              <button
                type="button"
                className="button-warning mt-3 px-4 py-2 text-sm"
                onClick={() => void upload.retryConfig()}
              >
                Retry
              </button>
            </div>
          ) : null}

          <UploadZone
            disabled={!upload.config || upload.configError}
            error={upload.error}
            errorRef={upload.errorRef}
            fileName={upload.selected?.file.name}
            fileSize={
              upload.selected
                ? formatBytes(upload.selected.file.size)
                : undefined
            }
            limitsText={upload.limitsText}
            onCancel={upload.cancelUpload}
            onFilesSelected={(files) => void upload.handleFiles(files)}
            phase={upload.phase}
            progress={upload.progress}
            resetFocusKey={upload.resetFocusKey}
            serviceMessage={upload.serviceMessage}
          />

          <section
            id="how-it-works"
            className="workflow-card"
            aria-labelledby="workflow-heading"
          >
            <h2 id="workflow-heading" className="output-label">
              How it works
            </h2>
            <ol className="workflow-list">
              {STEPS.map((step, index) => (
                <li key={step} className="workflow-step">
                  <span
                    className={
                      index === 0
                        ? "workflow-dot workflow-dot-active"
                        : "workflow-dot"
                    }
                  >
                    0{index + 1}
                  </span>
                  <span className="workflow-name">{step}</span>
                </li>
              ))}
            </ol>
          </section>

          <section
            id="privacy-details"
            className="privacy-panel privacy-anchor p-4"
            aria-labelledby="privacy-heading"
          >
            <h2 id="privacy-heading" className="privacy-title">
              Privacy and temporary files
            </h2>
            <p className="privacy-copy mt-2 text-sm">
              Uploaded sources and generated files stay private in temporary
              object storage. They are used only to build your image pack and
              are automatically deleted after the retention window.
            </p>
          </section>
        </section>

        <p className="sr-only" aria-live="polite">
          {upload.liveMessage}
        </p>
      </main>
    </>
  );
}

function LockIcon() {
  return (
    <svg width="13" height="13" viewBox="0 0 13 13" fill="none">
      <rect width="13" height="13" rx="3.5" fill="currentColor" />
      <rect
        x="3"
        y="4.5"
        width="7"
        height="5"
        rx="1.5"
        stroke="white"
        strokeWidth="1"
      />
      <path
        d="M4.5 4.5V4a2 2 0 013.5 0v.5"
        stroke="white"
        strokeLinecap="round"
      />
      <circle cx="6.5" cy="7" r="0.8" fill="white" />
    </svg>
  );
}

function ArrowIcon() {
  return (
    <svg width="9" height="9" viewBox="0 0 9 9" fill="none" aria-hidden="true">
      <path
        d="M1 8l7-7M8 1H2.5M8 1v5.5"
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="1.5"
      />
    </svg>
  );
}

function DownloadIcon() {
  return (
    <svg
      width="12"
      height="12"
      viewBox="0 0 12 12"
      fill="none"
      aria-hidden="true"
    >
      <path
        d="M6 1.5v7M6 8.5 3.5 6M6 8.5 8.5 6"
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="1.4"
      />
      <path
        d="M1.5 10.5h9"
        stroke="currentColor"
        strokeLinecap="round"
        strokeWidth="1.4"
      />
    </svg>
  );
}
