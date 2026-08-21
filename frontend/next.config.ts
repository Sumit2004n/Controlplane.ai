import type { NextConfig } from "next";

const backend = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const nextConfig = {
  allowedDevOrigins: ["*.agent.cvm.dev", "*.cvm.dev"],
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${backend}/api/:path*` },
    ];
  },
} as NextConfig;

export default nextConfig;
