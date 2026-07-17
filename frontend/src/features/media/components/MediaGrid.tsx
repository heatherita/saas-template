import { type ReactNode, useEffect, useState } from "react";
import { Eye, Pencil, Trash2, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import type { MediaAsset, MediaPresignedUrl } from "@/features/media/hooks/media";

type MediaGridProps = {
  assets: MediaAsset[];
  domainName: string;
  getPresignedUrl: (domainName: string, assetId: string) => Promise<MediaPresignedUrl>;
  getAssetDomainName?: (asset: MediaAsset) => string;
  blurPreviews?: boolean;
  onEdit?: (asset: MediaAsset) => void;
  onDelete?: (asset: MediaAsset) => Promise<void> | void;
  renderAssetActions?: (asset: MediaAsset) => ReactNode;
};

type UrlState = {
  loading: boolean;
  url?: string;
  error?: string;
};

function formatBytes(value: number | null | undefined) {
  if (!value) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  let size = value;
  let unit = 0;
  while (size >= 1024 && unit < units.length - 1) {
    size /= 1024;
    unit += 1;
  }
  return `${size.toFixed(unit === 0 ? 0 : 1)} ${units[unit]}`;
}

function formatDuration(durationMs: number | null | undefined) {
  if (!durationMs) return null;
  const totalSeconds = Math.round(durationMs / 1000);
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return `${minutes}:${seconds.toString().padStart(2, "0")}`;
}

function isImage(asset: MediaAsset) {
  return asset.mime.startsWith("image/");
}

function isVideo(asset: MediaAsset) {
  return asset.mime.startsWith("video/");
}

export function MediaGrid({
  assets,
  domainName,
  getPresignedUrl,
  getAssetDomainName,
  blurPreviews = false,
  onEdit,
  onDelete,
  renderAssetActions,
}: MediaGridProps) {
  const [urls, setUrls] = useState<Record<string, UrlState>>({});
  const [revealedAssetIds, setRevealedAssetIds] = useState<Set<string>>(new Set());
  const [unblurredAssetIds, setUnblurredAssetIds] = useState<Set<string>>(new Set());
  const [deletingAssetId, setDeletingAssetId] = useState<string | null>(null);
  const [selectedAssetId, setSelectedAssetId] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    const visibleAssets = assets.filter(
      (asset) => !blurPreviews || revealedAssetIds.has(asset.asset_id)
    );

    setUrls((prev) =>
      Object.fromEntries(
        assets.map((asset) => {
          if (blurPreviews && !revealedAssetIds.has(asset.asset_id)) {
            return [asset.asset_id, { loading: false }];
          }

          const existing = prev[asset.asset_id];
          return [
            asset.asset_id,
            existing?.url || existing?.error ? existing : { loading: true },
          ];
        })
      )
    );

    visibleAssets.forEach((asset) => {
      const existing = urls[asset.asset_id];
      if (existing?.url || existing?.loading) return;

      getPresignedUrl(getAssetDomainName?.(asset) || domainName, asset.asset_id)
        .then((result) => {
          if (cancelled) return;
          setUrls((prev) => ({
            ...prev,
            [asset.asset_id]: { loading: false, url: result.url },
          }));
        })
        .catch((err: any) => {
          if (cancelled) return;
          setUrls((prev) => ({
            ...prev,
            [asset.asset_id]: {
              loading: false,
              error: err?.message || "Unable to load preview",
            },
          }));
        });
    });

    return () => {
      cancelled = true;
    };
  }, [assets, blurPreviews, domainName, getAssetDomainName, getPresignedUrl, revealedAssetIds]);

  if (assets.length === 0) {
    return <div className="rounded border bg-white p-4 text-sm text-slate-600">No media assets found.</div>;
  }

  async function handleDelete(asset: MediaAsset) {
    if (!onDelete || deletingAssetId) return;

    const title = asset.title || asset.current_filename;
    const confirmed = window.confirm(`Delete "${title}"?`);
    if (!confirmed) return;

    setDeletingAssetId(asset.asset_id);
    try {
      await onDelete(asset);
    } finally {
      setDeletingAssetId(null);
    }
  }

  function revealAsset(asset: MediaAsset) {
    setRevealedAssetIds((prev) => {
      if (prev.has(asset.asset_id)) return prev;
      const next = new Set(prev);
      next.add(asset.asset_id);
      return next;
    });
  }

  function unblurAsset(asset: MediaAsset) {
    setUnblurredAssetIds((prev) => {
      if (prev.has(asset.asset_id)) return prev;
      const next = new Set(prev);
      next.add(asset.asset_id);
      return next;
    });
  }

  function openLargeView(asset: MediaAsset) {
    const state = urls[asset.asset_id];
    if (!state?.url || (!isImage(asset) && !isVideo(asset))) return;
    setSelectedAssetId(asset.asset_id);
  }

  const selectedAsset = assets.find((asset) => asset.asset_id === selectedAssetId) || null;
  const selectedUrl = selectedAsset ? urls[selectedAsset.asset_id]?.url : undefined;
  const selectedTitle = selectedAsset
    ? selectedAsset.title || selectedAsset.current_filename
    : "Media preview";

  return (
    <>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {assets.map((asset) => {
          const previewWithheld = blurPreviews && !revealedAssetIds.has(asset.asset_id);
          const previewBlurred = blurPreviews && revealedAssetIds.has(asset.asset_id) && !unblurredAssetIds.has(asset.asset_id);
          const state = previewWithheld ? { loading: false } : urls[asset.asset_id] || { loading: true };
          const title = asset.title || asset.current_filename;
          const duration = formatDuration(asset.duration_ms);
          const metadata = asset.metadata_json || {};
          const promptPreview = metadata.prompt?.trim();
          const assetDomainName = getAssetDomainName?.(asset) || "";
          const assetActions = renderAssetActions?.(asset);

          return (
            <article key={asset.asset_id} className="overflow-hidden rounded border bg-white">
              <div className="relative flex aspect-video items-center justify-center overflow-hidden bg-slate-100">
                {previewWithheld ? (
                  <div className="flex h-full w-full flex-col items-center justify-center gap-3 bg-slate-200 px-4 text-center">
                    <div className="text-sm font-medium text-slate-700">Preview hidden</div>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      className="bg-white/90"
                      onClick={() => revealAsset(asset)}
                      aria-label={`Reveal preview for ${title}`}
                    >
                      <Eye className="h-4 w-4" aria-hidden="true" />
                      <span>Reveal</span>
                    </Button>
                  </div>
                ) : state.loading ? (
                  <div className="text-sm text-slate-500">Loading preview...</div>
                ) : state.error ? (
                  <div className="px-3 text-center text-sm text-red-700">{state.error}</div>
                ) : state.url && isImage(asset) ? (
                  <>
                    <button
                      type="button"
                      className="h-full w-full cursor-zoom-in bg-transparent p-0 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900 focus-visible:ring-offset-2"
                      onClick={() => openLargeView(asset)}
                      aria-label={`Open large view for ${title}`}
                      disabled={previewBlurred}
                    >
                      <img
                        src={state.url}
                        alt={asset.alt_text || title}
                        className={`h-full w-full object-contain ${previewBlurred ? "scale-105 blur-md" : ""}`}
                        loading="lazy"
                      />
                    </button>
                    {previewBlurred && (
                      <div className="absolute inset-0 flex items-center justify-center bg-black/25">
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          className="bg-white/90"
                          onClick={() => unblurAsset(asset)}
                          aria-label={`Show ${title} clearly`}
                        >
                          <Eye className="h-4 w-4" aria-hidden="true" />
                          <span>Show clearly</span>
                        </Button>
                      </div>
                    )}
                  </>
                ) : state.url && isVideo(asset) ? (
                  <button
                    type="button"
                    className="h-full w-full cursor-zoom-in bg-black p-0 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900 focus-visible:ring-offset-2"
                    onClick={() => openLargeView(asset)}
                    aria-label={`Open large view for ${title}`}
                  >
                    <video
                      src={state.url}
                      className="h-full w-full bg-black"
                      preload="metadata"
                      muted
                      playsInline
                    />
                  </button>
                ) : (
                  <div className="text-sm text-slate-500">Preview unavailable</div>
                )}
              </div>

              <div className="space-y-2 p-3">
                <div className="flex items-start gap-2">
                  <div className="min-w-0 flex-1">
                    <h2 className="truncate text-sm font-semibold" title={title}>
                      {title}
                    </h2>
                    <div className="truncate text-xs text-slate-500" title={asset.current_filename}>
                      {asset.current_filename}
                    </div>
                    {assetDomainName && assetDomainName !== domainName && (
                      <div className="truncate text-xs text-slate-500" title={assetDomainName}>
                        {assetDomainName}
                      </div>
                    )}
                  </div>
                  <div className="flex shrink-0 gap-1">
                    {onEdit && (
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon"
                        className="h-8 w-8 text-slate-500 hover:text-slate-900"
                        onClick={() => onEdit(asset)}
                        title="Edit metadata"
                        aria-label={`Edit metadata for ${title}`}
                      >
                        <Pencil className="h-4 w-4" aria-hidden="true" />
                      </Button>
                    )}
                    {onDelete && (
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon"
                        className="h-8 w-8 text-slate-500 hover:text-red-700"
                        onClick={() => void handleDelete(asset)}
                        disabled={deletingAssetId === asset.asset_id}
                        title="Delete media"
                        aria-label={`Delete ${title}`}
                      >
                        <Trash2 className="h-4 w-4" aria-hidden="true" />
                      </Button>
                    )}
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-2 text-xs text-slate-600">
                  <div>{asset.mime}</div>
                  <div className="text-right">{formatBytes(asset.size_bytes)}</div>
                  <div>{asset.width && asset.height ? `${asset.width} x ${asset.height}` : "-"}</div>
                  <div className="text-right">{duration || asset.moderation_status}</div>
                </div>

                {asset.tags && asset.tags.length > 0 && (
                  <div className="flex flex-wrap gap-1">
                    {asset.tags.slice(0, 4).map((tag) => (
                      <span key={tag} className="rounded bg-slate-100 px-2 py-0.5 text-xs text-slate-600">
                        {tag}
                      </span>
                    ))}
                    {asset.tags.length > 4 && (
                      <span className="rounded bg-slate-100 px-2 py-0.5 text-xs text-slate-600">
                        +{asset.tags.length - 4}
                      </span>
                    )}
                  </div>
                )}

                {(metadata.generator || metadata.model || metadata.license || metadata.credit) && (
                  <div className="space-y-1 text-xs text-slate-600">
                    {(metadata.generator || metadata.model) && (
                      <div className="truncate" title={[metadata.generator, metadata.model].filter(Boolean).join(" / ")}>
                        {[metadata.generator, metadata.model].filter(Boolean).join(" / ")}
                      </div>
                    )}
                    {(metadata.license || metadata.credit) && (
                      <div className="truncate" title={[metadata.license, metadata.credit].filter(Boolean).join(" / ")}>
                        {[metadata.license, metadata.credit].filter(Boolean).join(" / ")}
                      </div>
                    )}
                  </div>
                )}

                {promptPreview && (
                  <p className="line-clamp-2 text-xs text-slate-500" title={promptPreview}>
                    {promptPreview}
                  </p>
                )}

                {assetActions && (
                  <div className="border-t pt-3">
                    {assetActions}
                  </div>
                )}
              </div>
            </article>
          );
        })}
      </div>

      <Dialog
        open={Boolean(selectedAsset && selectedUrl)}
        onOpenChange={(open) => {
          if (!open) setSelectedAssetId(null);
        }}
      >
        <DialogContent className="relative max-h-[94vh] !max-w-[94vw] overflow-y-auto rounded-lg p-3 sm:p-4">
          <div className="absolute right-3 top-3">
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="h-8 w-8 text-slate-500 hover:text-slate-900"
              onClick={() => setSelectedAssetId(null)}
              aria-label="Close large view"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </Button>
          </div>

          <DialogHeader>
            <DialogTitle>{selectedTitle}</DialogTitle>
            {selectedAsset && (
              <DialogDescription>
                {selectedAsset.current_filename}
              </DialogDescription>
            )}
          </DialogHeader>

          <div className="flex max-h-[78vh] items-center justify-center overflow-hidden rounded bg-black">
            {selectedAsset && selectedUrl && isImage(selectedAsset) ? (
              <img
                src={selectedUrl}
                alt={selectedAsset.alt_text || selectedTitle}
                className="max-h-[78vh] w-auto max-w-full object-contain"
              />
            ) : selectedAsset && selectedUrl && isVideo(selectedAsset) ? (
              <video
                src={selectedUrl}
                controls
                autoPlay
                className="max-h-[78vh] w-auto max-w-full bg-black"
                preload="metadata"
              />
            ) : null}
          </div>
        </DialogContent>
      </Dialog>
    </>
  );
}
