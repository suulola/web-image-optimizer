import Link from "next/link";

import type { PublicManifest } from "@/lib/api";
import { formatDateTime } from "@/lib/results";

type ExpirationNoticeProps = {
  manifest: PublicManifest;
  onOptimizeAnother: () => void;
};

export function ExpirationNotice({
  manifest,
  onOptimizeAnother,
}: ExpirationNoticeProps) {
  return (
    <section className="results-panel results-expiration">
      <div>
        <p className="eyebrow">Temporary files</p>
        <h2>These files expire on {formatDateTime(manifest.expires_at)}.</h2>
        <p>Uploaded and generated files are automatically deleted.</p>
      </div>
      <Link
        href="/"
        className="button-secondary px-5 py-3 text-sm"
        onClick={onOptimizeAnother}
      >
        Optimize another image
      </Link>
    </section>
  );
}
