import { useCallback, useEffect, useMemo, useState } from "react";
import { Check, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { MediaGrid } from "@/features/media/components/MediaGrid";
import { useMedia, type MediaAsset, type MediaModerationStatus } from "@/features/media/hooks/media";
import { extractErrorMessage } from "@/lib/utils";

function isPendingPreviewableMedia(asset: MediaAsset) {
  return asset.moderation_status === "pending" && (asset.mime.startsWith("image/") || asset.mime === "video/mp4");
}

export default function PlatformAdminMediaPage() {
  const { listPlatformAdminMedia, getPlatformAdminMediaUrl, moderatePlatformAdminMedia } = useMedia();
  const [assets, setAssets] = useState<MediaAsset[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [moderationStatus, setModerationStatus] = useState<string | null>(null);
  const [moderatingAsset, setModeratingAsset] = useState<{
    assetId: string;
    status: MediaModerationStatus;
  } | null>(null);

  const pendingMedia = useMemo(() => assets.filter(isPendingPreviewableMedia), [assets]);
  const getAssetDomainName = useCallback((asset: MediaAsset) => asset.domain_name || "", []);

  useEffect(() => {
    let cancelled = false;

    async function loadMedia() {
      setLoading(true);
      setError(null);
      try {
        const nextAssets = await listPlatformAdminMedia();
        if (!cancelled) setAssets(nextAssets);
      } catch (err: any) {
        if (!cancelled) setError(err?.message || "Unable to load admin media");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    void loadMedia();

    return () => {
      cancelled = true;
    };
  }, [listPlatformAdminMedia]);

  async function handleModerate(asset: MediaAsset, nextStatus: MediaModerationStatus) {
    const domainName = asset.domain_name || "";
    if (!domainName || moderatingAsset) return;

    setModeratingAsset({ assetId: asset.asset_id, status: nextStatus });
    setModerationStatus(null);
    try {
      const updatedAssets = await moderatePlatformAdminMedia(domainName, [asset.asset_id], nextStatus);
      const updatedAsset = updatedAssets.find((item) => item.asset_id === asset.asset_id);

      setAssets((prev) =>
        prev.map((item) =>
          item.asset_id === asset.asset_id
            ? updatedAsset || { ...item, moderation_status: nextStatus }
            : item
        )
      );
      setModerationStatus(`${asset.current_filename} ${nextStatus}.`);
    } catch (err) {
      setModerationStatus(`Moderation failed: ${extractErrorMessage(err)}`);
    } finally {
      setModeratingAsset(null);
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
        <h1 className="text-2xl font-semibold">Pending Media</h1>
        <p className="text-sm text-slate-600">
          {pendingMedia.length} pending item{pendingMedia.length === 1 ? "" : "s"} across all domains
        </p>
      </div>

      {moderationStatus && (
        <div className="rounded border bg-slate-50 p-3 text-sm text-slate-700">
          {moderationStatus}
        </div>
      )}

      <MediaGrid
        assets={pendingMedia}
        domainName=""
        getPresignedUrl={getPlatformAdminMediaUrl}
        getAssetDomainName={getAssetDomainName}
        blurPreviews
        renderAssetActions={(asset) => {
          const approving = moderatingAsset?.assetId === asset.asset_id && moderatingAsset.status === "approved";
          const rejecting = moderatingAsset?.assetId === asset.asset_id && moderatingAsset.status === "rejected";

          return (
            <div className="grid grid-cols-2 gap-2">
              <Button
                type="button"
                size="sm"
                onClick={() => void handleModerate(asset, "approved")}
                disabled={Boolean(moderatingAsset)}
                aria-label={`Approve ${asset.title || asset.current_filename}`}
              >
                <Check className="h-4 w-4" aria-hidden="true" />
                <span>{approving ? "Saving" : "Approve"}</span>
              </Button>
              <Button
                type="button"
                variant="destructive"
                size="sm"
                onClick={() => void handleModerate(asset, "rejected")}
                disabled={Boolean(moderatingAsset)}
                aria-label={`Reject ${asset.title || asset.current_filename}`}
              >
                <X className="h-4 w-4" aria-hidden="true" />
                <span>{rejecting ? "Saving" : "Reject"}</span>
              </Button>
            </div>
          );
        }}
      />
    </div>
  );
}
