import Link from "next/link";

export function PrivacyStatement() {
  return (
    <section className="privacy-pill" aria-label="Privacy and retention">
      <ShieldIcon />
      <p>
        Files are <strong>private and auto-deleted</strong> after 24 hours.{" "}
        <Link href="/privacy">Learn more →</Link>
      </p>
    </section>
  );
}

function ShieldIcon() {
  return (
    <svg
      width="11"
      height="13"
      viewBox="0 0 11 13"
      fill="none"
      aria-hidden="true"
    >
      <path
        d="M5.5 1 1 3.5v2.8c0 2.8 2 5.4 4.5 5.9 2.5-.5 4.5-3.1 4.5-5.9V3.5L5.5 1z"
        stroke="currentColor"
        strokeLinejoin="round"
        strokeWidth="1.3"
      />
      <path
        d="m3.5 6.5 1.4 1.4 2.6-2.8"
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="1.3"
      />
    </svg>
  );
}
