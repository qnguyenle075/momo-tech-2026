import type { NextConfig } from "next";

// Trang tĩnh thuần (SPA): mọi dữ liệu lấy từ API Lambda phía client.
// Deploy được lên Vercel hoặc S3 + CloudFront như nhau.
const nextConfig: NextConfig = {
  output: "export",
  images: { unoptimized: true },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
