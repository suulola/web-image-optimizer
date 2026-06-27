import { useState } from "react";
import type { UseMutationResult } from "@tanstack/react-query";

import type {
  DownloadResponse,
  ManifestAsset,
  PublicManifest,
} from "@/lib/api";
import {
  formatBytesPrecise,
  formatNumber,
  groupedAssetsByWidth,
  savingsForAsset,
  smallestAssetIdsByWidth,
  triggerBrowserDownload,
} from "@/lib/results";

type AssetsListProps = {
  manifest: PublicManifest;
  assetDownloadMutation: UseMutationResult<DownloadResponse, Error, string>;
};

export function AssetsList({
  assetDownloadMutation,
  manifest,
}: AssetsListProps) {
  const [pendingAssetId, setPendingAssetId] = useState<string | null>(null);
  const [downloadError, setDownloadError] = useState<string | null>(null);
  const smallestIds = smallestAssetIdsByWidth(manifest.assets);

  async function downloadAsset(asset: ManifestAsset) {
    setPendingAssetId(asset.asset_id);
    setDownloadError(null);
    try {
      const download = await assetDownloadMutation.mutateAsync(asset.asset_id);
      triggerBrowserDownload(download.url, download.filename);
    } catch {
      setDownloadError(`Could not download ${asset.filename}. Try again.`);
    } finally {
      setPendingAssetId(null);
    }
  }

  return (
    <section
      className="results-panel results-assets"
      aria-labelledby="assets-title"
    >
      <div className="results-section-header">
        <div>
          <p className="eyebrow">Generated assets</p>
          <h2 id="assets-title">Compare each file</h2>
        </div>
        <p>Grouped by width so formats can be compared directly.</p>
      </div>

      {downloadError ? (
        <p className="results-inline-error" role="alert">
          {downloadError}
        </p>
      ) : null}

      <div className="results-table-wrap">
        <table className="results-asset-table">
          <thead>
            <tr>
              <th scope="col">Filename</th>
              <th scope="col">Format</th>
              <th scope="col">Dimensions</th>
              <th scope="col">File size</th>
              <th scope="col">Change from source</th>
              <th scope="col">Status</th>
              <th scope="col">Download</th>
            </tr>
          </thead>
          <tbody>
            {groupedAssetsByWidth(manifest.assets).map(([width, assets]) => (
              <AssetGroupRows
                key={width}
                assets={assets}
                pendingAssetId={pendingAssetId}
                smallestIds={smallestIds}
                sourceBytes={manifest.source.size_bytes}
                onDownload={downloadAsset}
              />
            ))}
          </tbody>
        </table>
      </div>

      <div className="results-asset-cards">
        {groupedAssetsByWidth(manifest.assets).map(([width, assets]) => (
          <section key={width} aria-labelledby={`width-${width}`}>
            <h3 id={`width-${width}`}>{formatNumber(width)}px wide</h3>
            <div className="results-asset-card-grid">
              {assets.map((asset) => (
                <AssetCard
                  key={asset.asset_id}
                  asset={asset}
                  isPending={pendingAssetId === asset.asset_id}
                  isSmallest={smallestIds.has(asset.asset_id)}
                  sourceBytes={manifest.source.size_bytes}
                  onDownload={downloadAsset}
                />
              ))}
            </div>
          </section>
        ))}
      </div>
    </section>
  );
}

function AssetGroupRows({
  assets,
  onDownload,
  pendingAssetId,
  smallestIds,
  sourceBytes,
}: {
  assets: ManifestAsset[];
  pendingAssetId: string | null;
  smallestIds: Set<string>;
  sourceBytes: number;
  onDownload: (asset: ManifestAsset) => void;
}) {
  return (
    <>
      <tr className="results-width-row">
        <th colSpan={7} scope="rowgroup">
          {formatNumber(assets[0]?.width || 0)}px wide
        </th>
      </tr>
      {assets.map((asset) => (
        <tr key={asset.asset_id}>
          <td>{asset.filename}</td>
          <td>{asset.format.toUpperCase()}</td>
          <td>
            {formatNumber(asset.width)} × {formatNumber(asset.height)}
          </td>
          <td>{formatBytesPrecise(asset.size_bytes)}</td>
          <td>
            <SavingsLabel
              sourceBytes={sourceBytes}
              outputBytes={asset.size_bytes}
            />
          </td>
          <td>
            {smallestIds.has(asset.asset_id) ? (
              <span className="results-smallest-badge">
                Smallest at this width
              </span>
            ) : (
              "—"
            )}
          </td>
          <td>
            <DownloadAssetButton
              asset={asset}
              isPending={pendingAssetId === asset.asset_id}
              onDownload={onDownload}
            />
          </td>
        </tr>
      ))}
    </>
  );
}

function AssetCard({
  asset,
  isPending,
  isSmallest,
  onDownload,
  sourceBytes,
}: {
  asset: ManifestAsset;
  isPending: boolean;
  isSmallest: boolean;
  sourceBytes: number;
  onDownload: (asset: ManifestAsset) => void;
}) {
  return (
    <article className="results-asset-card">
      <div>
        <h4>{asset.filename}</h4>
        {isSmallest ? (
          <span className="results-smallest-badge">Smallest at this width</span>
        ) : null}
      </div>
      <dl>
        <div>
          <dt>Format</dt>
          <dd>{asset.format.toUpperCase()}</dd>
        </div>
        <div>
          <dt>Dimensions</dt>
          <dd>
            {formatNumber(asset.width)} × {formatNumber(asset.height)}
          </dd>
        </div>
        <div>
          <dt>File size</dt>
          <dd>{formatBytesPrecise(asset.size_bytes)}</dd>
        </div>
        <div>
          <dt>Change</dt>
          <dd>
            <SavingsLabel
              sourceBytes={sourceBytes}
              outputBytes={asset.size_bytes}
            />
          </dd>
        </div>
      </dl>
      <DownloadAssetButton
        asset={asset}
        isPending={isPending}
        onDownload={onDownload}
      />
    </article>
  );
}

function SavingsLabel({
  outputBytes,
  sourceBytes,
}: {
  outputBytes: number;
  sourceBytes: number;
}) {
  const savings = savingsForAsset(sourceBytes, outputBytes);
  return (
    <span className={`results-savings results-savings-${savings.tone}`}>
      {savings.label}
    </span>
  );
}

function DownloadAssetButton({
  asset,
  isPending,
  onDownload,
}: {
  asset: ManifestAsset;
  isPending: boolean;
  onDownload: (asset: ManifestAsset) => void;
}) {
  return (
    <button
      type="button"
      className="button-secondary px-3 py-2 text-xs"
      disabled={isPending}
      aria-label={`Download ${asset.filename}`}
      onClick={() => onDownload(asset)}
    >
      {isPending ? "Preparing…" : "Download"}
    </button>
  );
}
