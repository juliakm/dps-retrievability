import { defineConfig } from 'astro/config';

// Served at https://juliakm.com/dps-retrievability/ (PLAN.md section 7).
export default defineConfig({
  site: 'https://juliakm.com',
  base: '/dps-retrievability',
  trailingSlash: 'always',
  // The site reads the allowlisted export in ../runs/exports.
  vite: { server: { fs: { allow: ['..'] } } },
});
