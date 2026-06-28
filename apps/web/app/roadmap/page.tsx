import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Roadmap | Web Image Optimizer",
  description:
    "Planned improvements and future product ideas for Web Image Optimizer.",
};

const ROADMAP_ITEMS = [
  "Batch upload and multi-image packs.",
  "Saved presets for common format, width, quality, and code settings.",
  "Better visual comparison tools for original versus generated outputs.",
  "More explicit accessibility helpers for alt text and decorative-image decisions.",
  "Direct export to S3-compatible buckets, project folders, or CDN origins.",
  "More code targets and framework examples.",
  "Custom filename templates and asset path presets.",
  "Reusable project profiles for teams that ship the same image patterns repeatedly.",
  "User accounts for longer-lived history and saved jobs.",
  "Rate limiting, abuse controls, and clearer usage quotas.",
  "Operational dashboards for queue health, conversion failures, and storage cleanup.",
  "Optional paid permanent storage for users who want hosted image packs.",
];

export default function RoadmapPage() {
  return (
    <main className="info-page">
      <Link className="privacy-back-link" href="/">
        ← Back to upload
      </Link>

      <section className="info-hero" aria-labelledby="roadmap-title">
        <p className="eyebrow-pill px-4 py-1.5">Roadmap</p>
        <h1 id="roadmap-title" className="info-page-title">
          What we plan to add next.
        </h1>
        <p className="info-page-lede">
          The first version handles one image at a time. These are the features
          that would make it more useful for repeat work, larger projects, and
          production teams.
        </p>
      </section>

      <section className="info-panel roadmap-list-panel p-5">
        <h2 className="info-card-title">Planned additions</h2>
        <ul className="info-list roadmap-list mt-4">
          {ROADMAP_ITEMS.map((item) => (
            <li key={item}>
              <span className="roadmap-checkmark" aria-hidden="true">
                ✔️
              </span>
              <span>{item}</span>
            </li>
          ))}
        </ul>
        <p className="roadmap-suggestion mt-5">
          Have a feature suggestion? Email{" "}
          <a href="mailto:oluwaseyisuulola@gmail.com">
            oluwaseyisuulola@gmail.com
          </a>
          .
        </p>
      </section>
    </main>
  );
}
