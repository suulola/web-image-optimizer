import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Architecture | Web Image Optimizer",
  description:
    "A concise C4 architecture overview of the Web Image Optimizer application.",
};

const DIAGRAMS = [
  {
    title: "System context",
    description:
      "A website developer uploads one source image and receives optimized assets, code examples, and a downloadable ZIP for their own project.",
    src: "/architecture/c4-level1-context.svg",
    width: 700,
    height: 340,
  },
  {
    title: "Container view",
    description:
      "The web app handles the interface, the API coordinates state and storage, workers run CPU-heavy image work, Redis stores temporary job state, and object storage holds private artifacts.",
    src: "/architecture/c4-level2-container.svg",
    width: 720,
    height: 570,
  },
  {
    title: "API component view",
    description:
      "The API keeps HTTP routes thin, moves business rules into services, and isolates Redis/S3 access behind repositories and storage clients.",
    src: "/architecture/c4-level3-api-components.svg",
    width: 720,
    height: 560,
  },
];

export default function ArchitecturePage() {
  return (
    <main className="info-page">
      <Link className="privacy-back-link" href="/">
        ← Back to upload
      </Link>

      <section className="info-hero" aria-labelledby="architecture-title">
        <p className="eyebrow-pill px-4 py-1.5">Architecture</p>
        <h1 id="architecture-title" className="info-page-title">
          How the app is put together.
        </h1>
        <p className="info-page-lede">
          Web Image Optimizer is split into a Next.js frontend, a FastAPI API,
          Celery workers, Redis, and private S3-compatible object storage. The
          API coordinates jobs; workers do the image processing.
        </p>
      </section>

      <section
        className="architecture-stack"
        aria-label="Architecture diagrams"
      >
        {DIAGRAMS.map((diagram) => (
          <figure key={diagram.src} className="architecture-figure">
            <figcaption>
              <h2 className="info-card-title">{diagram.title}</h2>
              <p className="info-card-copy mt-2">{diagram.description}</p>
            </figcaption>
            <div className="architecture-image-frame">
              <Image
                src={diagram.src}
                alt={`${diagram.title} diagram`}
                width={diagram.width}
                height={diagram.height}
                sizes="(min-width: 960px) 720px, calc(100vw - 3rem)"
                unoptimized
              />
            </div>
          </figure>
        ))}
      </section>
    </main>
  );
}
