import { FileText, UploadCloud, X } from "lucide-react";
import { useId, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { cn } from "@/utils/cn";
import { formatBytes } from "@/utils/format";

function validateFile(file: File, extensions: string[], maxMb: number): string | null {
  const name = file.name.toLowerCase();
  if (!extensions.some((extension) => name.endsWith(extension.toLowerCase())))
    return `Unsupported file type. Use ${extensions.join(", ")}.`;
  if (file.size === 0) return "This file is empty.";
  if (file.size > maxMb * 1024 * 1024) return `This file is ${formatBytes(file.size)}. The limit is ${maxMb} MB.`;
  return null;
}

export function FileDropzone({
  label,
  file,
  onChange,
  extensions,
  maxMb,
  disabled,
}: {
  label: string;
  file: File | null;
  onChange: (file: File | null) => void;
  extensions: string[];
  maxMb: number;
  disabled?: boolean;
}) {
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const id = useId();

  const accept = (next: File | undefined) => {
    if (!next) return;
    const problem = validateFile(next, extensions, maxMb);
    setError(problem);
    if (!problem) onChange(next);
  };

  return (
    <div>
      <input
        ref={input}
        id={id}
        type="file"
        className="peer sr-only"
        aria-label={label}
        aria-describedby={`${id}-note`}
        accept={extensions.join(",")}
        disabled={disabled}
        onChange={(event) => {
          accept(event.target.files?.[0]);
          event.target.value = "";
        }}
      />
      {file ? (
        <div className="flex items-center gap-4 rounded-xl border border-success/35 bg-success/8 p-4">
          <span className="grid size-11 shrink-0 place-items-center rounded-lg bg-success/15">
            <FileText className="size-5 text-success" aria-hidden />
          </span>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium">{file.name}</p>
            <p className="text-xs text-muted-foreground">{formatBytes(file.size)}</p>
          </div>
          <Button
            variant="ghost"
            size="icon"
            disabled={disabled}
            aria-label={`Remove ${file.name}`}
            onClick={() => {
              onChange(null);
              input.current?.focus();
            }}
          >
            <X />
          </Button>
        </div>
      ) : (
        <label
          htmlFor={id}
          onDragOver={(event) => {
            event.preventDefault();
            if (!disabled) setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(event) => {
            event.preventDefault();
            setDragging(false);
            if (!disabled) accept(event.dataTransfer.files[0]);
          }}
          className={cn(
            "flex min-h-40 cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-input px-4 py-8 text-center transition-all hover:border-brand-blue/60 hover:bg-primary/5 peer-focus-visible:border-ring",
            dragging && "scale-[1.01] border-brand-cyan bg-primary/10",
            disabled && "pointer-events-none opacity-50",
          )}
        >
          <UploadCloud
            className={cn("mb-3 size-8 text-primary transition-transform", dragging && "-translate-y-1")}
            aria-hidden
          />
          <span className="text-sm font-medium">{dragging ? "Drop to add" : "Drop a file here, or browse"}</span>
          <span id={`${id}-note`} className="mt-1 text-xs text-muted-foreground">
            {extensions.map((item) => item.replace(".", "").toUpperCase()).join(", ")} up to {maxMb} MB
          </span>
        </label>
      )}
      {error && (
        <p role="alert" className="mt-2 text-xs text-destructive">
          {error}
        </p>
      )}
    </div>
  );
}
