/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'standalone',
  reactStrictMode: true,
  eslint: {
    // ESLint runs in CI separately; skip during Docker build
    ignoreDuringBuilds: true,
  },
  typescript: {
    // Type errors also checked in CI; skip during Docker build
    ignoreBuildErrors: true,
  },
  images: {
    domains: ['localhost', 'backend'],
  },
  env: {
    NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
  },
};

module.exports = nextConfig;
