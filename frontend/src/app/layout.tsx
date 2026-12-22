import type { Metadata } from "next";
import Link from "next/link";
import "@fontsource-variable/schibsted-grotesk";
import { SignOut } from "@/components/SignOut";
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
          <div>
            <Link href="/">MADE</Link>
            <SignOut />
          </div>
        </header>
        <main>{children}</main>
      </body>
    </html>
  );
}
