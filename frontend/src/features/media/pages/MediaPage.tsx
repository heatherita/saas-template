import { useEffect, useState } from "react";
import { Check, Copy, Image as ImageIcon } from "lucide-react";

import { useAuth } from "@/app/providers/auth-provider";
import { Button } from "@/components/ui/button";
import { MediaGrid } from "@/features/media/components/MediaGrid";
import { MediaMetadataDialog } from "@/features/media/components/MediaMetadataDialog";
import { MediaUploadDropzone } from "@/features/media/components/MediaUploadDropzone";
import { useMedia, usePublicMedia, type MediaAsset, type MediaUpdatePayload, type PublicDomainInfo } from "@/features/media/hooks/media";
import { extractErrorMessage } from "@/lib/utils";

function toDisplayUrl(url: string) {
  return /^https?:\/\//i.test(url) ? url : `https://${url}`;
}

async function copyTextToClipboard(text: string) {
  if (navigator.clipboard?.writeText) {
    await navigator.clipboard.writeText(text);
    return;
  }

  const textarea = document.createElement("textarea");
  textarea.value = text;
  textarea.setAttribute("readonly", "");
  textarea.style.position = "fixed";
  textarea.style.opacity = "0";
  document.body.appendChild(textarea);
  textarea.select();
  const copied = document.execCommand("copy");
  document.body.removeChild(textarea);

  if (!copied) {
    throw new Error("Unable to copy link");
  }
}

export default function MediaPage() {
  const { domain, user } = useAuth();
  const { listMedia, getMediaUrl, uploadMedia, deleteMedia, updateMedia, setDomainPreviewMedia } = useMedia();
  const { getPublicDomain } = usePublicMedia();
  const [assets, setAssets] = useState<MediaAsset[]>([]);
  const [domainInfo, setDomainInfo] = useState<PublicDomainInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState<string | null>(null);
  const [editingAsset, setEditingAsset] = useState<MediaAsset | null>(null);
  const [savingMetadata, setSavingMetadata] = useState(false);
  const [metadataError, setMetadataError] = useState<string | null>(null);
  const [previewAssetStatus, setPreviewAssetStatus] = useState<string | null>(null);
  const [savingPreviewAssetId, setSavingPreviewAssetId] = useState<string | null>(null);
  const [shareCopyStatus, setShareCopyStatus] = useState<"idle" | "copied" | "error">("idle");

  const isDomainAdmin = Boolean(
    user?.is_platform_admin ||
    user?.domains?.some((membership) => (
      membership.role === "domain_admin" &&
      membership.domain?.id === domain?.id
    ))
  );

  async function loadMedia() {
    if (!domain?.name) return;
    setLoading(true);
    setError(null);
    try {
      const nextAssets = await listMedia(domain.name);
      setAssets(nextAssets);
    } catch (err: any) {
      setError(err?.message || "Unable to load media");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!domain?.name) return;

    let cancelled = false;

    async function loadMediaForEffect() {
      setLoading(true);
      setError(null);
      try {
        const nextAssets = await listMedia(domain.name);
        if (!cancelled) setAssets(nextAssets);
      } catch (err: any) {
        if (!cancelled) setError(err?.message || "Unable to load media");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    void loadMediaForEffect();

    return () => {
      cancelled = true;
    };
  }, [domain?.name, listMedia]);

  useEffect(() => {
    if (!domain?.name) {
      setDomainInfo(null);
      return;
    }

    let cancelled = false;

    getPublicDomain(domain.name)
      .then((nextDomainInfo) => {
        if (!cancelled) setDomainInfo(nextDomainInfo);
      })
      .catch(() => {
        if (!cancelled) setDomainInfo(null);
      });

    return () => {
      cancelled = true;
    };
  }, [domain?.name, getPublicDomain]);

  async function handleUpload(files: FileList) {
    if (!domain?.name || files.length === 0) return;

    const selected = Array.from(files);
    setUploading(true);
    setUploadStatus(null);
    setError(null);

    const failures: string[] = [];
    let uploaded = 0;

    for (const file of selected) {
      try {
        await uploadMedia(domain.name, file);
        uploaded += 1;
      } catch (err) {
        failures.push(`${file.name}: ${extractErrorMessage(err)}`);
      }
    }

    if (uploaded > 0) {
      await loadMedia();
    }

    if (failures.length > 0) {
      setUploadStatus(`Uploaded ${uploaded} of ${selected.length} file${selected.length === 1 ? "" : "s"}.\n${failures.join("\n")}`);
    } else {
      setUploadStatus(`Uploaded ${uploaded} file${uploaded === 1 ? "" : "s"}.`);
    }

    setUploading(false);
  }

  async function handleDelete(asset: MediaAsset) {
    if (!domain?.name) return;

    setUploadStatus(null);
    try {
      await deleteMedia(domain.name, asset.asset_id);
      setAssets((prev) => prev.filter((item) => item.asset_id !== asset.asset_id));
    } catch (err) {
      setUploadStatus(`Delete failed: ${extractErrorMessage(err)}`);
    }
  }

  async function handleSaveMetadata(asset: MediaAsset, patch: MediaUpdatePayload) {
    if (!domain?.name) return;

    setSavingMetadata(true);
    setMetadataError(null);
    try {
      const updated = await updateMedia(domain.name, asset.asset_id, patch);
      setAssets((prev) => prev.map((item) => (item.asset_id === updated.asset_id ? updated : item)));
      setEditingAsset(null);
    } catch (err) {
      setMetadataError(extractErrorMessage(err));
    } finally {
      setSavingMetadata(false);
    }
  }

  async function handleSetPreviewAsset(asset: MediaAsset) {
    if (!domain?.name || savingPreviewAssetId) return;

    setPreviewAssetStatus(null);
    setSavingPreviewAssetId(asset.asset_id);
    try {
      const result = await setDomainPreviewMedia(domain.name, asset.asset_id);
      setDomainInfo((prev) => ({
        name: prev?.name || domain.name,
        fullname: prev?.fullname,
        url: prev?.url,
        preview_media_asset_id: result.preview_media_asset_id,
      }));
      setPreviewAssetStatus("Preview image updated.");
    } catch (err) {
      setPreviewAssetStatus(`Preview update failed: ${extractErrorMessage(err)}`);
    } finally {
      setSavingPreviewAssetId(null);
    }
  }

  async function handleCopyShareLink() {
    if (!domain?.name) return;

    const shareUrl = new URL(`/m/${encodeURIComponent(domain.name)}`, window.location.origin).toString();
    try {
      await copyTextToClipboard(shareUrl);
      setShareCopyStatus("copied");
      window.setTimeout(() => setShareCopyStatus("idle"), 1800);
    } catch {
      setShareCopyStatus("error");
      window.setTimeout(() => setShareCopyStatus("idle"), 2400);
    }
  }

  if (loading) {
    return <div className="mx-auto max-w-5xl p-4">Loading media...</div>;
  }

  if (error) {
    return <div className="mx-auto max-w-5xl p-4 text-red-700">Error: {error}</div>;
  }

  return (
    <div className="mx-auto max-w-5xl space-y-4 p-4">
      <div>
        <h1 className="text-2xl font-semibold">Media</h1>
        <div className="mt-1 flex flex-wrap items-center gap-2">
          {domainInfo?.url ? (
            <a
              className="text-sm text-blue-700 underline underline-offset-2 hover:text-blue-900"
              href={toDisplayUrl(domainInfo.url)}
              target="_blank"
              rel="noreferrer"
            >
              {domain?.name}
            </a>
          ) : (
            <p className="text-sm text-slate-600">{domain?.name}</p>
          )}
          <Button
            type="button"
            variant="ghost"
            size="icon"
            className="size-8"
            onClick={() => void handleCopyShareLink()}
            aria-label={`Copy sharing link for ${domain?.name || "this domain"}`}
            title="Copy sharing link"
            disabled={!domain?.name}
          >
            {shareCopyStatus === "copied" ? (
              <Check className="h-4 w-4 text-emerald-700" aria-hidden="true" />
            ) : (
              <Copy className="h-4 w-4" aria-hidden="true" />
            )}
          </Button>
          {shareCopyStatus === "copied" && (
            <span className="text-xs text-emerald-700">Copied</span>
          )}
          {shareCopyStatus === "error" && (
            <span className="text-xs text-red-700">Copy failed</span>
          )}
        </div>
      </div>

      <MediaUploadDropzone busy={uploading} onFiles={(files) => void handleUpload(files)} />

      {uploadStatus && (
        <div className="whitespace-pre-wrap rounded border bg-slate-50 p-3 text-sm text-slate-700">
          {uploadStatus}
        </div>
      )}

      {previewAssetStatus && (
        <div className="rounded border bg-slate-50 p-3 text-sm text-slate-700">
          {previewAssetStatus}
        </div>
      )}

      <MediaGrid
        assets={assets}
        domainName={domain?.name || ""}
        getPresignedUrl={getMediaUrl}
        onEdit={(asset) => {
          setMetadataError(null);
          setEditingAsset(asset);
        }}
        onDelete={(asset) => void handleDelete(asset)}
        renderAssetActions={(asset) => {
          if (!isDomainAdmin || !asset.mime.startsWith("image/")) return null;

          const isSelected = domainInfo?.preview_media_asset_id === asset.asset_id;
          const canSetPreview = asset.is_enabled && asset.moderation_status === "approved";

          return (
            <div className="space-y-2">
              {isSelected ? (
                <span className="inline-flex rounded bg-emerald-50 px-2 py-1 text-xs font-medium text-emerald-700">
                  Preview image
                </span>
              ) : (
                <span className="text-xs text-slate-500">
                  {canSetPreview ? "Use as preview image" : "Approve image to use as preview"}
                </span>
              )}
              {!isSelected && (
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  className="w-full"
                  disabled={!canSetPreview || Boolean(savingPreviewAssetId)}
                  onClick={() => void handleSetPreviewAsset(asset)}
                >
                  <ImageIcon className="h-4 w-4" aria-hidden="true" />
                  <span>{savingPreviewAssetId === asset.asset_id ? "Saving..." : "Set as preview"}</span>
                </Button>
              )}
            </div>
          );
        }}
      />

      <MediaMetadataDialog
        asset={editingAsset}
        open={Boolean(editingAsset)}
        saving={savingMetadata}
        error={metadataError}
        onOpenChange={(open) => {
          if (!open) {
            setEditingAsset(null);
            setMetadataError(null);
          }
        }}
        onSave={(asset, patch) => void handleSaveMetadata(asset, patch)}
      />
    </div>
  );
}
