import type { NextConfig } from "next";

const config: NextConfig = {
  output: "standalone",   // the Dockerfile copies .next/standalone
  env: {
    NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000",
    NEXT_PUBLIC_WS_URL: process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000",
  },
};
export default config;
