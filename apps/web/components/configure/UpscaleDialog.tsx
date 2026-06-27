import { Fragment, useEffect, useId, useRef } from "react";

import { formatNumber } from "@/lib/format";

type UpscaleDialogProps = {
  sourceWidth: number;
  width: number | null;
  onCancel: () => void;
  onConfirm: (width: number) => void;
};

export function UpscaleDialog({
  sourceWidth,
  width,
  onCancel,
  onConfirm,
}: UpscaleDialogProps) {
  const dialogRef = useRef<HTMLDialogElement | null>(null);
  const titleId = useId();

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) {
      return;
    }
    if (width !== null && !dialog.open) {
      dialog.showModal();
    }
    if (width === null && dialog.open) {
      dialog.close();
    }
  }, [width]);

  return (
    <dialog
      ref={dialogRef}
      className="upscale-dialog"
      aria-labelledby={titleId}
      onCancel={(event) => {
        event.preventDefault();
        onCancel();
      }}
      onClose={onCancel}
    >
      {width !== null ? (
        <Fragment>
          <h2 id={titleId}>This width is larger than the source.</h2>
          <p>
            {formatNumber(width)}px is larger than the source width of{" "}
            {formatNumber(sourceWidth)}px. Upscaling adds pixels but not real
            detail.
          </p>
          <div className="review-actions">
            <button
              type="button"
              className="button-primary px-5 py-3 text-sm"
              onClick={() => onConfirm(width)}
            >
              Add upscaled width
            </button>
            <button
              type="button"
              className="button-secondary px-4 py-2 text-sm"
              onClick={onCancel}
            >
              Keep original maximum
            </button>
          </div>
        </Fragment>
      ) : null}
    </dialog>
  );
}
