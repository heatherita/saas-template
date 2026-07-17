import { useCallback, useEffect, useState } from "react";
import { useParams } from "react-router-dom";

import { MediaGrid } from "@/features/media/components/MediaGrid";
import { usePublicMedia, type MediaAsset, type PublicDomainInfo } from "@/features/media/hooks/media";

function toDisplayUrl(url: string) {
  return /^https?:\/\//i.test(url) ? url : `https://${url}`;
}

export default function PublicMediaPage() {
  const { domainName } = useParams();
  const { getPublicDomain, listAllPublicMedia, listPublicMedia, getPublicMediaUrl } = usePublicMedia();
  const [assets, setAssets] = useState<MediaAsset[]>([]);
  const [domainInfo, setDomainInfo] = useState<PublicDomainInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const getAssetDomainName = useCallback(
    (asset: MediaAsset) => asset.domain_name || domainName || "",
    [domainName]
  );

  useEffect(() => {
    let cancelled = false;

    async function loadMedia() {
      setLoading(true);
      setError(null);
      try {
        const [nextAssets, nextDomainInfo] = await Promise.all([
          domainName ? listPublicMedia(domainName) : listAllPublicMedia(),
          domainName ? getPublicDomain(domainName).catch(() => null) : Promise.resolve(null),
        ]);
        if (!cancelled) {
          setAssets(nextAssets);
          setDomainInfo(nextDomainInfo);
        }
      } catch (err: any) {
        if (!cancelled) setError(err?.message || "Unable to load media");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    void loadMedia();

    return () => {
      cancelled = true;
    };
  }, [domainName, getPublicDomain, listAllPublicMedia, listPublicMedia]);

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
        {domainName && domainInfo?.url ? (
          <a
            className="text-sm text-blue-700 underline underline-offset-2 hover:text-blue-900"
            href={toDisplayUrl(domainInfo.url)}
            target="_blank"
            rel="noreferrer"
          >
            {domainName}
          </a>
        ) : (
          <p className="text-sm text-slate-600">
            {domainName || "Approved images and videos from all domains"}
          </p>
        )}
      </div>

      <MediaGrid
        assets={assets}
        domainName={domainName || ""}
        getPresignedUrl={getPublicMediaUrl}
        getAssetDomainName={getAssetDomainName}
      />
    </div>
  );
}
