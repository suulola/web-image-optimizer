"use client";

import { useEffect, useId, useRef, useState } from "react";
import type { DragEvent, RefObject } from "react";

import { ErrorMessage } from "@/components/ErrorMessage";
import { ProgressBar } from "@/components/ProgressBar";

export type UploadPhase = "idle" | "uploading" | "analyzing";

type UploadError = {
  message: string;
  recovery: string;
};

type UploadZoneProps = {
  disabled?: boolean;
  error: UploadError | null;
  errorRef: RefObject<HTMLDivElement | null>;
  fileName?: string;
  fileSize?: string;
  limitsText: string;
  onCancel: () => void;
  onFilesSelected: (files: FileList) => void;
  phase: UploadPhase;
  progress: number | null;
  resetFocusKey?: number;
  serviceMessage?: string;
};

export function UploadZone({
  disabled = false,
  error,
  errorRef,
  fileName,
  fileSize,
  limitsText,
  onCancel,
  onFilesSelected,
  phase,
  progress,
  resetFocusKey = 0,
  serviceMessage,
}: UploadZoneProps) {
  const inputId = useId();
  const inputRef = useRef<HTMLInputElement | null>(null);
  const chooseButtonRef = useRef<HTMLButtonElement | null>(null);
  const [isDragOver, setIsDragOver] = useState(false);
  const isBusy = phase === "uploading" || phase === "analyzing";

  useEffect(() => {
    if (resetFocusKey > 0) {
      chooseButtonRef.current?.focus();
    }
  }, [resetFocusKey]);

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setIsDragOver(false);
    if (disabled || isBusy) {
      return;
    }
    onFilesSelected(event.dataTransfer.files);
  }

  return (
    <section className="space-y-4" aria-labelledby="upload-heading">
      <div
        className={[
          "upload-panel relative overflow-hidden p-5 transition sm:p-7",
          isDragOver ? "upload-panel-active" : "",
          disabled ? "upload-panel-disabled" : "",
        ].join(" ")}
        onDragEnter={(event) => {
          event.preventDefault();
          if (!disabled && !isBusy) {
            setIsDragOver(true);
          }
        }}
        onDragOver={(event) => {
          event.preventDefault();
        }}
        onDragLeave={(event) => {
          if (
            !event.currentTarget.contains(event.relatedTarget as Node | null)
          ) {
            setIsDragOver(false);
          }
        }}
        onDrop={handleDrop}
      >
        <div className="upload-glow upload-glow-accent -top-24 right-6 size-48" />
        <div className="upload-glow upload-glow-warm -bottom-28 left-10 size-56" />

        <div className="relative grid gap-5">
          <div>
            <p className="eyebrow">Image intake</p>
            <h2 id="upload-heading" className="section-title mt-2">
              {isDragOver
                ? "Drop the image to upload"
                : "Drop one image here, or choose a file"}
            </h2>
            <p className="muted-copy mt-2">Supports JPEG, PNG, or WebP</p>
            <p className="subtle-copy mt-1 text-sm">{limitsText}</p>
          </div>

          <input
            ref={inputRef}
            id={inputId}
            className="sr-only"
            type="file"
            accept="image/jpeg,image/png,image/webp"
            disabled={disabled || isBusy}
            aria-describedby={error ? "upload-error" : undefined}
            onChange={(event) => {
              if (event.target.files) {
                onFilesSelected(event.target.files);
                event.target.value = "";
              }
            }}
          />

          <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <button
              ref={chooseButtonRef}
              type="button"
              className={[
                "button-primary px-5 py-3 text-sm",
                disabled || isBusy ? "button-primary-disabled" : "",
              ].join(" ")}
              disabled={disabled || isBusy}
              aria-controls={inputId}
              onClick={() => inputRef.current?.click()}
            >
              Choose image
            </button>
            {serviceMessage ? (
              <p className="muted-copy text-sm">{serviceMessage}</p>
            ) : null}
          </div>

          {fileName ? (
            <div className="file-chip p-4 text-sm">
              <p className="file-chip-title">{fileName}</p>
              {fileSize ? <p>{fileSize}</p> : null}
            </div>
          ) : null}

          {phase === "uploading" ? (
            <div className="space-y-3">
              <ProgressBar
                label={
                  progress === null
                    ? "Uploading image..."
                    : `Uploading ${progress}%`
                }
                percent={progress}
              />
              <button
                type="button"
                className="button-secondary px-4 py-2 text-sm"
                onClick={onCancel}
              >
                Cancel upload
              </button>
            </div>
          ) : null}

          {phase === "analyzing" ? (
            <div className="analysis-panel p-4">
              <p className="analysis-title">Checking image...</p>
              <p className="analysis-copy mt-1 text-sm">
                We are reading the image dimensions, format, transparency, and
                best responsive defaults.
              </p>
            </div>
          ) : null}

          {error ? (
            <ErrorMessage
              ref={errorRef}
              message={error.message}
              recovery={error.recovery}
            />
          ) : null}
        </div>
      </div>
    </section>
  );
}
