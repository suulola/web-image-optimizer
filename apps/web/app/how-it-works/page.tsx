import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "How it works | Web Image Optimizer",
  description:
    "The upload, recommendation, conversion, and download flow behind Web Image Optimizer.",
};

const PROCESS_STEPS = [
  {
    label: "01",
    title: "Upload one source image",
    body: "Start with a static JPEG, PNG, or WebP. The app checks the file size and image limits before creating a temporary processing job.",
  },
  {
    label: "02",
    title: "Analyze the source",
    body: "The backend reads dimensions, format, transparency, aspect ratio, and image characteristics. This gives the configure screen enough context to suggest practical defaults.",
  },
  {
    label: "03",
    title: "Review recommended settings",
    body: "Choose output formats, responsive widths, quality levels, image role, loading behavior, and code preferences. Defaults are selected, but every important choice remains visible.",
  },
  {
    label: "04",
    title: "Convert in the background",
    body: "A worker process uses pyvips to generate optimized variants while the web UI tracks job progress. The API stays responsive because CPU-heavy conversion does not run in the request handler.",
  },
  {
    label: "05",
    title: "Package assets and code",
    body: "The result includes generated images, a manifest, examples for common implementation targets, and a ZIP package for downloading the complete image pack.",
  },
  {
    label: "06",
    title: "Expire temporary files",
    body: "Source files and generated outputs are stored privately and removed after the retention window. The MVP is built for temporary conversion, not permanent asset hosting.",
  },
];

const PIPELINE_ITEMS = [
  "Next.js provides the upload, configure, progress, and results screens.",
  "FastAPI exposes the versioned API and keeps route handlers thin.",
  "Redis stores temporary job state, sessions, leases, counters, and queue state.",
  "Celery workers process image analysis, conversion, packaging, and cleanup jobs.",
  "MinIO/S3-compatible storage holds private temporary source and output objects.",
];

export default function HowItWorksPage() {
  return (
    <main className="info-page">
      <Link className="privacy-back-link" href="/">
        ← Back to upload
      </Link>

      <section className="info-hero" aria-labelledby="how-it-works-title">
        <p className="eyebrow-pill px-4 py-1.5">How it works</p>
        <h1 id="how-it-works-title" className="info-page-title">
          One image moves through a private conversion line.
        </h1>
        <p className="info-page-lede">
          The product is intentionally narrow: upload one static source,
          configure the image pack, let the worker generate responsive assets,
          then download the result before temporary files expire.
        </p>
      </section>

      <section className="process-rail" aria-label="Conversion steps">
        {PROCESS_STEPS.map((step) => (
          <article key={step.label} className="process-step-card">
            <span className="process-step-index">{step.label}</span>
            <div>
              <h2 className="info-card-title">{step.title}</h2>
              <p className="info-card-copy mt-2">{step.body}</p>
            </div>
          </article>
        ))}
      </section>

      <section className="info-split-grid" aria-label="System pipeline">
        <article className="info-panel p-5">
          <h2 className="info-card-title">What runs behind the scenes</h2>
          <ul className="info-list mt-4">
            {PIPELINE_ITEMS.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </article>

        <article className="info-panel info-panel-accent p-5">
          <h2 className="info-card-title">Why the flow is staged</h2>
          <p className="info-card-copy mt-3">
            Image conversion can be slow and memory-heavy. Splitting the work
            into upload, analysis, configuration, background processing, and
            packaging keeps the API responsive and makes recovery clearer when a
            job fails.
          </p>
          <Link className="info-action-link mt-5" href="/roadmap">
            See what is planned next →
          </Link>
        </article>
      </section>
    </main>
  );
}
