import { useEffect, useMemo, useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import type { MediaAsset, MediaUpdatePayload, MediaUserMetadata } from "@/features/media/hooks/media";

type MediaMetadataDialogProps = {
  asset: MediaAsset | null;
  open: boolean;
  saving?: boolean;
  error?: string | null;
  onOpenChange: (open: boolean) => void;
  onSave: (asset: MediaAsset, patch: MediaUpdatePayload) => Promise<void> | void;
};

type FormState = {
  title: string;
  description: string;
  tags: string;
  generator: string;
  model: string;
  prompt: string;
  credit: string;
  license: string;
};

function toFormState(asset: MediaAsset | null): FormState {
  const metadata = asset?.metadata_json || {};
  return {
    title: asset?.title || "",
    description: asset?.description || "",
    tags: (asset?.tags || []).join(", "),
    generator: metadata.generator || "",
    model: metadata.model || "",
    prompt: metadata.prompt || "",
    credit: metadata.credit || "",
    license: metadata.license || "",
  };
}

function splitTags(value: string) {
  const tags = value
    .split(",")
    .map((tag) => tag.trim())
    .filter(Boolean);
  return tags.length > 0 ? tags : null;
}

function emptyToNull(value: string) {
  const trimmed = value.trim();
  return trimmed.length > 0 ? trimmed : null;
}

export function MediaMetadataDialog({
  asset,
  open,
  saving = false,
  error,
  onOpenChange,
  onSave,
}: MediaMetadataDialogProps) {
  const initial = useMemo(() => toFormState(asset), [asset]);
  const [form, setForm] = useState<FormState>(initial);

  useEffect(() => {
    setForm(initial);
  }, [initial]);

  if (!asset) return null;

  function updateField<K extends keyof FormState>(field: K, value: FormState[K]) {
    setForm((prev) => ({ ...prev, [field]: value }));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!asset || saving) return;

    const previousMetadata = asset.metadata_json || {};
    const metadata: MediaUserMetadata = {
      ...previousMetadata,
      generator: emptyToNull(form.generator),
      model: emptyToNull(form.model),
      prompt: emptyToNull(form.prompt),
      credit: emptyToNull(form.credit),
      license: emptyToNull(form.license),
    };

    await onSave(asset, {
      title: emptyToNull(form.title),
      description: emptyToNull(form.description),
      tags: splitTags(form.tags),
      metadata_json: metadata,
    });
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Edit media metadata</DialogTitle>
          <DialogDescription>{asset.current_filename}</DialogDescription>
        </DialogHeader>

        <form className="space-y-4" onSubmit={(event) => void handleSubmit(event)}>
          <div className="grid gap-3 sm:grid-cols-2">
            <label className="space-y-1 text-sm font-medium text-slate-700">
              <span>Title</span>
              <Input value={form.title} onChange={(event) => updateField("title", event.target.value)} />
            </label>

            <label className="space-y-1 text-sm font-medium text-slate-700">
              <span>Tags</span>
              <Input
                value={form.tags}
                onChange={(event) => updateField("tags", event.target.value)}
                placeholder="portrait, campaign, web"
              />
            </label>
          </div>

          <label className="space-y-1 text-sm font-medium text-slate-700">
            <span>Description</span>
            <textarea
              className="min-h-20 w-full rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-xs outline-none focus-visible:border-ring focus-visible:ring-2 focus-visible:ring-ring/50"
              value={form.description}
              onChange={(event) => updateField("description", event.target.value)}
            />
          </label>

          <div className="grid gap-3 sm:grid-cols-2">
            <label className="space-y-1 text-sm font-medium text-slate-700">
              <span>Generator</span>
              <Input
                value={form.generator}
                onChange={(event) => updateField("generator", event.target.value)}
                placeholder="ComfyUI"
              />
            </label>

            <label className="space-y-1 text-sm font-medium text-slate-700">
              <span>Model</span>
              <Input
                value={form.model}
                onChange={(event) => updateField("model", event.target.value)}
                placeholder="FLUX.1-dev"
              />
            </label>
          </div>

          <label className="space-y-1 text-sm font-medium text-slate-700">
            <span>Prompt</span>
            <textarea
              className="min-h-32 w-full rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-xs outline-none focus-visible:border-ring focus-visible:ring-2 focus-visible:ring-ring/50"
              value={form.prompt}
              onChange={(event) => updateField("prompt", event.target.value)}
            />
          </label>

          <div className="grid gap-3 sm:grid-cols-2">
            <label className="space-y-1 text-sm font-medium text-slate-700">
              <span>Credit</span>
              <Input value={form.credit} onChange={(event) => updateField("credit", event.target.value)} />
            </label>

            <label className="space-y-1 text-sm font-medium text-slate-700">
              <span>License</span>
              <Input value={form.license} onChange={(event) => updateField("license", event.target.value)} />
            </label>
          </div>

          {error && <div className="rounded border border-red-200 bg-red-50 p-2 text-sm text-red-700">{error}</div>}

          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)} disabled={saving}>
              Cancel
            </Button>
            <Button type="submit" disabled={saving}>
              {saving ? "Saving..." : "Save"}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
