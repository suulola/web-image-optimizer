import type { UseMutationResult } from "@tanstack/react-query";
import type { RefObject } from "react";

import type { DownloadResponse, PublicManifest } from "@/lib/api";
import {
  formatDateTime,
  resultSummary,
  triggerBrowserDownload,
} from "@/lib/results";

type CompletionHeaderProps = {
  headingRef?: RefObject<HTMLHeadingElement | null>;
  manifest: PublicManifest;
  packageDownloadMutation: UseMutationResult<DownloadResponse, Error, void>;
};

export function CompletionHeader({
  headingRef,
  manifest,
  packageDownloadMutation,
}: CompletionHeaderProps) {
  const expiresAt = formatDateTime(manifest.expires_at);

  async function downloadAll() {
    const download = await packageDownloadMutation.mutateAsync();
    triggerBrowserDownload(download.url, download.filename);
  }

  return (
    <header className="results-header">
      <div>
        <p className="eyebrow">Complete</p>
        <h1 ref={headingRef} id="results-heading" tabIndex={-1}>
          Your image pack is ready
        </h1>
        <p>{resultSummary(manifest)}</p>
      </div>
      <div className="results-download-card">
        <button
          type="button"
          className="button-primary px-5 py-3 text-sm"
          disabled={packageDownloadMutation.isPending}
          onClick={() => void downloadAll()}
        >
          {packageDownloadMutation.isPending ? "Preparing…" : "Download all"}
        </button>
        <p>Includes generated images, code examples, and a README.</p>
        {packageDownloadMutation.isError ? (
          <p className="results-inline-error" role="alert">
            Could not create the package download. Try again.
          </p>
        ) : null}
      </div>
      <p className="results-expiration-pill">
        Expires on {expiresAt}. Uploaded and generated files are automatically
        deleted.
      </p>
    </header>
  );
}
