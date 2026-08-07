import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "MADE — Multi-Agent Decision Engine",
  description: "Production-grade multi-agent decision making system",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
