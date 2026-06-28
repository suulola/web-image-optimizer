import { Fragment, useEffect, useId, useRef } from "react";

export type ConfigureConfirmationAction =
  | "choose-different"
  | "convert"
  | "reset";

type ConfigureConfirmationDialogProps = {
  action: ConfigureConfirmationAction | null;
  isSubmitting?: boolean;
  onCancel: () => void;
  onConfirm: (action: ConfigureConfirmationAction) => void;
};

const CONFIRMATION_COPY: Record<
  ConfigureConfirmationAction,
  {
    confirmLabel: string;
    description: string;
    title: string;
  }
> = {
  "choose-different": {
    confirmLabel: "Choose a different image",
    description:
      "Your current settings for this image will be discarded and you will return to upload.",
    title: "Are you sure you want to choose a different image?",
  },
  convert: {
    confirmLabel: "Convert image",
    description:
      "This starts the conversion job with the settings shown in the review step.",
    title: "Are you sure you want to convert this image?",
  },
  reset: {
    confirmLabel: "Reset to defaults",
    description:
      "Your current changes will be replaced with the default settings for this image.",
    title: "Are you sure you want to reset to defaults?",
  },
};

export function ConfigureConfirmationDialog({
  action,
  isSubmitting = false,
  onCancel,
  onConfirm,
}: ConfigureConfirmationDialogProps) {
  const dialogRef = useRef<HTMLDialogElement | null>(null);
  const titleId = useId();
  const descriptionId = useId();

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) {
      return;
    }
    if (action && !dialog.open) {
      dialog.showModal();
    }
    if (!action && dialog.open) {
      dialog.close();
    }
  }, [action]);

  return (
    <dialog
      ref={dialogRef}
      className="confirmation-dialog"
      aria-labelledby={titleId}
      aria-describedby={descriptionId}
      onCancel={(event) => {
        event.preventDefault();
        onCancel();
      }}
      onClose={onCancel}
    >
      {action ? (
        <Fragment>
          <h2 id={titleId}>{CONFIRMATION_COPY[action].title}</h2>
          <p id={descriptionId}>{CONFIRMATION_COPY[action].description}</p>
          <div className="confirmation-dialog-actions">
            <button
              type="button"
              className="button-primary confirmation-dialog-button"
              disabled={isSubmitting}
              onClick={() => onConfirm(action)}
            >
              {action === "convert" && isSubmitting
                ? "Starting conversion..."
                : CONFIRMATION_COPY[action].confirmLabel}
            </button>
            <button
              type="button"
              className="button-secondary confirmation-dialog-button"
              disabled={isSubmitting}
              onClick={onCancel}
            >
              Keep current settings
            </button>
          </div>
        </Fragment>
      ) : null}
    </dialog>
  );
}
