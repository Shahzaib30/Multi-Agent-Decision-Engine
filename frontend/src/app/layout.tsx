import type { Metadata } from "next";
import Link from "next/link";
import "@fontsource-variable/schibsted-grotesk";
import "./globals.css";

export const metadata: Metadata = {
  title: "MADE: Multi-Agent Decision Engine",
  description: "Four AI agents research your decision, debate it and vote.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header className="top">
          <Link href="/">MADE</Link>
        </header>
        <main>{children}</main>
      </body>
    </html>
  );
}
