import { forwardRef } from "react";

type ErrorMessageProps = {
  message: string;
  recovery: string;
};

export const ErrorMessage = forwardRef<HTMLDivElement, ErrorMessageProps>(
  function ErrorMessage({ message, recovery }, ref) {
    return (
      <div
        ref={ref}
        id="upload-error"
        tabIndex={-1}
        role="alert"
        className="error-panel p-4"
      >
        <div className="flex gap-3">
          <span
            aria-hidden="true"
            className="error-badge grid size-7 shrink-0 place-items-center rounded-full text-sm font-black"
          >
            !
          </span>
          <div>
            <p className="font-semibold">{message}</p>
            <p className="error-recovery mt-1 text-sm">{recovery}</p>
          </div>
        </div>
      </div>
    );
  },
);
