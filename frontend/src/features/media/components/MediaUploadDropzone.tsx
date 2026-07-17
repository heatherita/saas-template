import { Upload } from "lucide-react";

type MediaUploadDropzoneProps = {
  busy?: boolean;
  onFiles: (files: FileList) => void;
};

const ACCEPTED_MEDIA = "image/jpeg,image/png,image/gif,image/webp,video/mp4";

export function MediaUploadDropzone({ busy = false, onFiles }: MediaUploadDropzoneProps) {
  const handleDrop = (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    if (!busy && event.dataTransfer.files?.length) {
      onFiles(event.dataTransfer.files);
    }
  };

  return (
    <div
      onDragOver={(event) => event.preventDefault()}
      onDrop={handleDrop}
      className="flex min-h-36 flex-col items-center justify-center gap-3 rounded border-2 border-dashed border-slate-300 bg-white p-6 text-center"
    >
      <Upload className="h-6 w-6 text-slate-500" aria-hidden="true" />
      <div>
        <p className="text-sm font-medium text-slate-800">Drop media files here</p>
        <p className="text-xs text-slate-500">JPG, PNG, GIF, WEBP, or MP4</p>
      </div>
      <label className="inline-flex cursor-pointer items-center rounded bg-emerald-600 px-3 py-2 text-sm font-medium text-white hover:bg-emerald-700 aria-disabled:cursor-not-allowed aria-disabled:opacity-60">
        <input
          type="file"
          accept={ACCEPTED_MEDIA}
          multiple
          hidden
          disabled={busy}
          onChange={(event) => event.target.files && onFiles(event.target.files)}
        />
        {busy ? "Uploading..." : "Browse files"}
      </label>
    </div>
  );
}
