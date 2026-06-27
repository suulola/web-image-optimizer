export type UploadPhase = "idle" | "uploading" | "analyzing";

export type UploadError = {
  message: string;
  recovery: string;
};

export type SelectedFile = {
  file: File;
  dimensions?: {
    width: number;
    height: number;
  };
};
