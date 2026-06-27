"use client";

import { useEffect, useId, useRef, useState } from "react";
import type { DragEvent, RefObject } from "react";

import { ErrorMessage } from "@/components/ErrorMessage";
import { ProgressBar } from "@/components/ProgressBar";
import type { UploadError, UploadPhase } from "@/lib/upload-types";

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
    <section aria-labelledby="upload-heading">
      <div
        className={[
          "upload-card",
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
        <div className="upload-dropzone">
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

          <div className="upload-icon" aria-hidden="true">
            <UploadCloudIcon />
          </div>

          <div className="upload-copy">
            <h2 id="upload-heading" className="upload-title">
              {isDragOver ? "Drop the image to upload" : "Drop one image here"}
            </h2>
            <p className="upload-subtitle">
              or{" "}
              <button
                ref={chooseButtonRef}
                type="button"
                className="upload-browse"
                disabled={disabled || isBusy}
                aria-controls={inputId}
                onClick={() => inputRef.current?.click()}
              >
                browse your files
              </button>
            </p>
          </div>

          <button
            type="button"
            className={[
              "button-primary px-9 py-3.5 text-sm",
              disabled || isBusy ? "button-primary-disabled" : "",
            ].join(" ")}
            disabled={disabled || isBusy}
            aria-controls={inputId}
            onClick={() => inputRef.current?.click()}
          >
            Choose image
          </button>

          <div className="upload-state-area">
            {serviceMessage ? (
              <p className="muted-copy text-sm">{serviceMessage}</p>
            ) : null}

            {fileName ? (
              <div className="file-chip px-4 py-3 text-sm">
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
              <div className="analysis-panel p-4 text-left">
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

        <div className="upload-meta">
          <div className="upload-accepts">
            <span className="upload-accepts-label">Accepts</span>
            {["JPEG", "PNG", "WebP"].map((format) => (
              <span key={format} className="upload-accepts-pill">
                {format}
              </span>
            ))}
          </div>
          <span className="upload-limits">{limitsText}</span>
        </div>
      </div>
    </section>
  );
}

function UploadCloudIcon() {
  return (
    <svg width="28" height="25" viewBox="0 0 28 25" fill="none">
      <path
        d="M14 19V10M14 10l-5 5M14 10l5 5"
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="2"
      />
      <path
        d="M24 20a8 8 0 10-13.3-7.2A5 5 0 103.5 21"
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="2"
      />
    </svg>
  );
}
