import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";

import "./globals.css";

export const metadata: Metadata = {
  title: "Web Image Optimizer",
  description: "Create responsive, production-ready web image packages.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <div className="app-shell">
          <header className="shell-header mx-auto flex w-full max-w-7xl items-center justify-between gap-4 px-4 py-5 sm:px-6 lg:px-8">
            <Link href="/" className="brand-link">
              Web Image Optimizer
            </Link>
            <p className="hidden text-sm font-semibold sm:block">
              Website-ready responsive image packs
            </p>
          </header>

          {children}

          <footer className="shell-footer mx-auto flex w-full max-w-7xl flex-col gap-2 px-4 py-8 text-sm sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
            <p>Supports JPEG, PNG, WebP → AVIF, WebP, JPEG, PNG.</p>
            <p>Private temporary files · v0.1.0</p>
          </footer>
        </div>
      </body>
    </html>
  );
}
