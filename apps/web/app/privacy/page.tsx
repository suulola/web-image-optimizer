import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Privacy | Web Image Optimizer",
  description:
    "How Web Image Optimizer handles temporary uploads, generated files, cookies, and retention.",
};

const PRIVACY_SECTIONS = [
  {
    title: "What is uploaded",
    body: "When you choose an image, the original file is uploaded so the service can analyze it, generate previews, and create the responsive image pack you requested.",
  },
  {
    title: "How files are used",
    body: "Uploaded sources and generated outputs are used only to process your current image job. They are not used to train models, build datasets, or create public galleries.",
  },
  {
    title: "Temporary retention",
    body: "Source files, generated images, manifests, and ZIP packages are temporary. Successful job artifacts are configured to expire after 24 hours. Failed or incomplete artifacts may be removed sooner.",
  },
  {
    title: "Download access",
    body: "Generated downloads use short-lived signed links. Anyone with a valid link during the retention window can download that file, so avoid sharing result links publicly.",
  },
  {
    title: "Session cookie",
    body: "The app uses a session cookie to associate your browser with your temporary jobs. It is used for product functionality, not cross-site advertising.",
  },
  {
    title: "What is not supported",
    body: "Do not upload confidential, regulated, or sensitive personal data. This MVP is designed for static website images and temporary processing, not long-term secure document storage.",
  },
];

export default function PrivacyPage() {
  return (
    <main className="privacy-page">
      <Link className="privacy-back-link" href="/">
        ← Back to upload
      </Link>

      <section className="privacy-hero" aria-labelledby="privacy-page-title">
        <p className="eyebrow-pill px-4 py-1.5">Privacy</p>
        <h1 id="privacy-page-title" className="privacy-page-title">
          Private temporary files, built for one image job at a time.
        </h1>
        <p className="privacy-page-lede">
          Web Image Optimizer keeps uploaded sources and generated outputs
          private by default, stores them temporarily, and automatically removes
          them after the configured retention window.
        </p>
      </section>

      <section className="privacy-page-grid" aria-label="Privacy details">
        {PRIVACY_SECTIONS.map((section) => (
          <article key={section.title} className="privacy-panel p-5">
            <h2 className="privacy-title">{section.title}</h2>
            <p className="privacy-copy mt-3 text-sm leading-6">
              {section.body}
            </p>
          </article>
        ))}
      </section>

      <section className="privacy-panel privacy-page-note p-5">
        <h2 className="privacy-title">Production note</h2>
        <p className="privacy-copy mt-3 text-sm leading-6">
          The current production configuration stores temporary files in private
          S3-compatible object storage and keeps Redis job/session state on the
          application server. If the service is redeployed or storage is reset,
          active temporary jobs may be lost and users can upload again.
        </p>
      </section>
    </main>
  );
}
