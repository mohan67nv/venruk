/** @type {import('next').NextConfig} */

/**
 * Dev must NOT use ../frontend as distDir — that folder is the static export
 * served by FastAPI. Mixing dev server artifacts there causes createClientModuleProxy
 * / deploymentId crashes on GET /.
 *
 * Use argv (not NODE_ENV) — Next evaluates config before NODE_ENV is set on build.
 */
const isProdBuild = process.argv.includes("build");

const nextConfig = {
  output: "export",
  distDir: isProdBuild ? "../frontend" : ".next",
  async headers() {
    return [
      {
        source: "/(.*)",
        headers: [
          { key: "X-Frame-Options", value: "DENY" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          {
            key: "Content-Security-Policy",
            value: "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; connect-src 'self'; font-src 'self' data:;",
          },
        ],
      },
    ];
  },
};

export default nextConfig;
