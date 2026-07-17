import { useAuth } from "@/app/providers/auth-provider";
import { useCallback } from "react";

export type MediaUserMetadata = {
  source_url?: string | null;
  credit?: string | null;
  license?: string | null;
  caption?: string | null;
  generator?: string | null;
  model?: string | null;
  prompt?: string | null;
  custom?: Record<string, unknown> | null;
};

export type ImageTechnicalMetadata = {
  kind: "image";
  width?: number | null;
  height?: number | null;
  format?: string | null;
  mode?: string | null;
  is_animated?: boolean;
  frame_count?: number | null;
};

export type VideoTechnicalMetadata = {
  kind: "video";
  width?: number | null;
  height?: number | null;
  duration_ms?: number | null;
  format_name?: string | null;
  codec_name?: string | null;
  avg_frame_rate?: string | null;
};

export type UnknownTechnicalMetadata = {
  kind: "unknown";
};

export type MediaTechnicalMetadata =
  | ImageTechnicalMetadata
  | VideoTechnicalMetadata
  | UnknownTechnicalMetadata;

export type MediaAsset = {
  asset_id: string;
  domain_id: number;
  domain_name?: string | null;
  source_key: string;
  original_filename: string;
  current_filename: string;
  mime: string;
  size_bytes: number;
  sha256: string;
  width?: number | null;
  height?: number | null;
  duration_ms?: number | null;
  title?: string | null;
  alt_text?: string | null;
  description?: string | null;
  tags?: string[] | null;
  metadata_json?: MediaUserMetadata | null;
  technical_metadata_json?: MediaTechnicalMetadata | null;
  moderation_status: "pending" | "approved" | "rejected";
  is_enabled: boolean;
  created_at?: string | null;
  updated_at?: string | null;
  deleted_at?: string | null;
};

export type MediaModerationStatus = MediaAsset["moderation_status"];

export type MediaPresignedUrl = {
  url: string;
  expiresAt: number;
};

export type PublicDomainInfo = {
  name: string;
  fullname?: string | null;
  url?: string | null;
  preview_media_asset_id?: string | null;
};

export type MediaUploadResponse = {
  ok: boolean;
  asset: MediaAsset;
};

export type MediaUpdatePayload = {
  title?: string | null;
  description?: string | null;
  tags?: string[] | null;
  metadata_json?: MediaUserMetadata | null;
};

export type DomainPreviewMediaResponse = {
  ok: boolean;
  domain_name: string;
  preview_media_asset_id: string;
};

export function useMedia() {
  const { authedFetch } = useAuth();

  const listMedia = useCallback(async function listMedia(domainName: string): Promise<MediaAsset[]> {
    const data = await authedFetch(`/media/list/${domainName}`, {
      method: "GET",
      credentials: "include",
    });
    return Array.isArray(data) ? data : data.assets || [];
  }, [authedFetch]);

  const listPlatformAdminMedia = useCallback(async function listPlatformAdminMedia(): Promise<MediaAsset[]> {
    const data = await authedFetch(`/media`, {
      method: "GET",
      credentials: "include",
    });
    return Array.isArray(data) ? data : data.assets || [];
  }, [authedFetch]);

  const getMediaUrl = useCallback(async function getMediaUrl(
    domainName: string,
    assetId: string
  ): Promise<MediaPresignedUrl> {
    return await authedFetch(`/media/${domainName}/${assetId}/presigned`, {
      method: "GET",
      credentials: "include",
    });
  }, [authedFetch]);

  const getPlatformAdminMediaUrl = useCallback(async function getPlatformAdminMediaUrl(
    domainName: string,
    assetId: string
  ): Promise<MediaPresignedUrl> {
    return await authedFetch(`/media/platform-admin/${domainName}/${assetId}/presigned`, {
      method: "GET",
      credentials: "include",
    });
  }, [authedFetch]);

  const uploadMedia = useCallback(async function uploadMedia(
    domainName: string,
    file: File
  ): Promise<MediaUploadResponse> {
    const form = new FormData();
    form.append("domain_name", domainName);
    form.append("file", file);

    return await authedFetch(`/media/upload`, {
      method: "POST",
      credentials: "include",
      body: form,
    });
  }, [authedFetch]);

  const deleteMedia = useCallback(async function deleteMedia(
    domainName: string,
    assetId: string
  ): Promise<{ ok: boolean; asset_id: string }> {
    return await authedFetch(`/media/${domainName}/${assetId}`, {
      method: "DELETE",
      credentials: "include",
    });
  }, [authedFetch]);

  const updateMedia = useCallback(async function updateMedia(
    domainName: string,
    assetId: string,
    patch: MediaUpdatePayload
  ): Promise<MediaAsset> {
    const data = await authedFetch<{ ok: boolean; asset: MediaAsset }>(`/media/${domainName}/${assetId}`, {
      method: "PATCH",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(patch),
    });
    return data.asset;
  }, [authedFetch]);

  const setDomainPreviewMedia = useCallback(async function setDomainPreviewMedia(
    domainName: string,
    assetId: string
  ): Promise<DomainPreviewMediaResponse> {
    return await authedFetch(`/setup/domain/${encodeURIComponent(domainName)}/preview-media`, {
      method: "PATCH",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ asset_id: assetId }),
    });
  }, [authedFetch]);

  const moderatePlatformAdminMedia = useCallback(async function moderatePlatformAdminMedia(
    domainName: string,
    assetIds: string[],
    moderationStatus: MediaModerationStatus
  ): Promise<MediaAsset[]> {
    const encodedDomainName = encodeURIComponent(domainName);
    const encodedAssetIds = assetIds.map((assetId) => encodeURIComponent(assetId)).join(",");
    const data = await authedFetch<{ ok: boolean; assets: MediaAsset[] }>(
      `/media/moderate/${encodedDomainName}/${encodedAssetIds}`,
      {
        method: "PATCH",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ moderation_status: moderationStatus }),
      }
    );
    return data.assets;
  }, [authedFetch]);

  return {
    listMedia,
    listPlatformAdminMedia,
    getMediaUrl,
    getPlatformAdminMediaUrl,
    uploadMedia,
    deleteMedia,
    updateMedia,
    setDomainPreviewMedia,
    moderatePlatformAdminMedia,
  };
}

export function usePublicMedia() {
  const getPublicDomain = useCallback(async function getPublicDomain(domainName: string): Promise<PublicDomainInfo> {
    const response = await fetch(`/public/domain/${encodeURIComponent(domainName)}`, {
      method: "GET",
      credentials: "include",
      headers: { Accept: "application/json" },
    });
    if (!response.ok) throw new Error(await response.text());
    return await response.json();
  }, []);

  const listAllPublicMedia = useCallback(async function listAllPublicMedia(): Promise<MediaAsset[]> {
    const response = await fetch(`/public/media`, {
      method: "GET",
      credentials: "include",
      headers: { Accept: "application/json" },
    });
    if (!response.ok) throw new Error(await response.text());
    const data = await response.json();
    return Array.isArray(data) ? data : data.assets || [];
  }, []);

  const listPublicMedia = useCallback(async function listPublicMedia(domainName: string): Promise<MediaAsset[]> {
    const response = await fetch(`/public/media/${encodeURIComponent(domainName)}`, {
      method: "GET",
      credentials: "include",
      headers: { Accept: "application/json" },
    });
    if (!response.ok) throw new Error(await response.text());
    const data = await response.json();
    return Array.isArray(data) ? data : data.assets || [];
  }, []);

  const getPublicMediaUrl = useCallback(async function getPublicMediaUrl(
    domainName: string,
    assetId: string
  ): Promise<MediaPresignedUrl> {
    const response = await fetch(`/public/media/${encodeURIComponent(domainName)}/${encodeURIComponent(assetId)}/presigned`, {
      method: "GET",
      credentials: "include",
      headers: { Accept: "application/json" },
    });
    if (!response.ok) throw new Error(await response.text());
    return await response.json();
  }, []);

  return { getPublicDomain, listAllPublicMedia, listPublicMedia, getPublicMediaUrl };
}
