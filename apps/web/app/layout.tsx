import type { Metadata } from "next";
import { DM_Serif_Display, Manrope } from "next/font/google";
import Link from "next/link";
import type { ReactNode } from "react";

import "./globals.scss";
import { Providers } from "./providers";

const manrope = Manrope({
  subsets: ["latin"],
  variable: "--font-manrope",
  weight: ["400", "500", "600", "700", "800"],
});

const dmSerif = DM_Serif_Display({
  subsets: ["latin"],
  style: ["normal", "italic"],
  variable: "--font-dm-serif",
  weight: "400",
});

export const metadata: Metadata = {
  title: "Web Image Optimizer",
  description: "Create responsive, production-ready web image packages.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="en" className={`${manrope.variable} ${dmSerif.variable}`}>
      <body>
        <div className="app-shell">
          <Providers>{children}</Providers>

          <footer className="shell-footer">
            <p>Supports JPEG, PNG, WebP → AVIF, WebP, JPEG, PNG.</p>
            <p>
              <Link href="/privacy">Private temporary files</Link> ·{" "}
              <Link href="/architecture">Architecture</Link> ·{" "}
              <Link href="/roadmap">Roadmap</Link> · v0.1.0
            </p>
          </footer>
        </div>
      </body>
    </html>
  );
}
