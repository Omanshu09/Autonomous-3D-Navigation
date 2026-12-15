const backend = (
  process.env.BACKEND_URL ||
  process.env.NEXT_PUBLIC_API_BASE_URL ||
  'https://autonomous-3d-navigation.onrender.com'
).replace(/\/+$/, '');

const nextConfig = {
  output: 'standalone',
  async rewrites() {
    return [
      { source: '/health', destination: `${backend}/health` },
      { source: '/api/:path*', destination: `${backend}/api/:path*` },
    ];
  },
};

export default nextConfig;
