// Aura-Risk · next.config.ts
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Proxy /api/* to the FastAPI backend in development
  async rewrites() {
    return [
      {
        source:      "/api/:path*",
        destination: `${process.env.BACKEND_URL ?? "http://localhost:8000"}/api/:path*`,
      },
    ];
  },

  // Allow Three.js and React Three Fiber to be bundled correctly
  webpack(config) {
    config.module.rules.push({
      test: /\.(glsl|vert|frag)$/,
      use:  "raw-loader",
    });
    return config;
  },

  experimental: {
    // Turbopack for faster dev builds
    turbo: {},
  },
};

export default nextConfig;
