import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

// Content-Security-Policy, generated at build time so `connect-src` always matches where the
// API lives: this site only (VITE_API_URL empty) or this site plus the API origin.
// Written twice: as a <meta> in index.html and as dist/_headers (Cloudflare Pages reads that file,
// and only a header can carry frame-ancestors).
function csp(apiUrl) {
  let api = '';
  try { api = new URL(apiUrl).origin; } catch { /* empty or invalid: same origin only */ }
  const policy = [
    "default-src 'self'", "script-src 'self'", "style-src 'self'", "img-src 'self' data:",
    "font-src 'self'", `connect-src 'self' ${api}`.trim(), "base-uri 'none'", "form-action 'self'",
    "object-src 'none'",
  ].join('; ');
  return {
    name: 'csp',
    apply: 'build', // the dev server needs inline scripts for hot reload, so no CSP there
    transformIndexHtml: (html) => html.replace('<!--csp-->', `<meta http-equiv="Content-Security-Policy" content="${policy}" />`),
    generateBundle() {
      const headers = [
        `Content-Security-Policy: ${policy}; frame-ancestors 'none'`,
        'X-Content-Type-Options: nosniff',
        'Referrer-Policy: strict-origin-when-cross-origin',
        'Permissions-Policy: camera=(), microphone=(), geolocation=()',
        'X-Frame-Options: DENY',
      ];
      this.emitFile({ type: 'asset', fileName: '_headers', source: `/*\n${headers.map((h) => `  ${h}`).join('\n')}\n` });
    },
  };
}

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), 'VITE_');
  return {
    base: './', // relative URLs: works from a domain root and from a sub-path
    plugins: [react(), csp(env.VITE_API_URL || '')],
    server: {
      host: '127.0.0.1',
      port: Number(process.env.PORT || 5380),
      strictPort: true,
      proxy: { '/api': `http://127.0.0.1:${process.env.API_PORT || 8380}` }, // so VITE_API_URL can stay empty in dev
    },
  };
});
