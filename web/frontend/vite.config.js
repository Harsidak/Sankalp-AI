import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const PUBLIC_PAGES = ['/', '/login', '/signup'];
const PRIVATE_PAGES = ['/dashboard', '/checkin', '/journal', '/habits', '/insights', '/chat', '/settings'];

// On Vercel the production domain is known at build time; SITE_URL overrides it.
const siteUrl = (
  process.env.SITE_URL ||
  (process.env.VERCEL_PROJECT_PRODUCTION_URL && `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}`) ||
  'http://localhost:5173'
).replace(/\/$/, '');

function seo() {
  const robots = [
    'User-agent: *',
    'Allow: /',
    ...PRIVATE_PAGES.map((page) => `Disallow: ${page}`),
    `Sitemap: ${siteUrl}/sitemap.xml`,
  ].join('\n');

  const sitemap = [
    '<?xml version="1.0" encoding="UTF-8"?>',
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ...PUBLIC_PAGES.map((page) => `  <url><loc>${siteUrl}${page}</loc></url>`),
    '</urlset>',
  ].join('\n');

  return {
    name: 'seo',
    transformIndexHtml: (html) => html.replaceAll('%SITE_URL%', siteUrl),
    generateBundle() {
      this.emitFile({ type: 'asset', fileName: 'robots.txt', source: `${robots}\n` });
      this.emitFile({ type: 'asset', fileName: 'sitemap.xml', source: `${sitemap}\n` });
    },
  };
}

export default defineConfig({
  plugins: [react(), seo()],
  server: {
    port: 5173,
    proxy: {
      // 127.0.0.1 rather than localhost: Node on Windows tries ::1 first, where uvicorn is not listening.
      '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true },
    },
  },
});
