export function PrivacyStatement() {
  return (
    <section className="privacy-panel p-4 text-sm">
      <p className="privacy-title">
        Uploaded and generated files are private, temporary, and automatically
        deleted.
      </p>
      <p className="mt-1">
        Completed files are retained for 24 hours by default.
      </p>
      <details className="group mt-3">
        <summary className="privacy-summary cursor-pointer font-semibold">
          How deletion works
        </summary>
        <p className="privacy-copy mt-2 leading-6">
          Files are stored privately while your image is processed. Download
          links are issued only when requested, expire quickly, and cleanup
          removes uploaded sources, generated assets, manifests, and ZIP
          packages after the retention window.
        </p>
      </details>
    </section>
  );
}
