/// <reference types="vitest/config" />
import { copyFileSync } from 'node:fs'
import { resolve } from 'node:path'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import type { Plugin } from 'vite'

/** Vercel serves 404.html with a real 404 status for unknown URLs; the app then shows its own not-found page. */
function notFoundPage(): Plugin {
  let outDir = ''
  return {
    name: 'not-found-page',
    apply: 'build',
    configResolved(config) {
      outDir = resolve(config.root, config.build.outDir)
    },
    closeBundle() {
      copyFileSync(resolve(outDir, 'index.html'), resolve(outDir, '404.html'))
    },
  }
}

// The FastAPI backend runs on :8000 in development. On Vercel both live on one origin.
export default defineConfig({
  plugins: [react(), tailwindcss(), notFoundPage()],
  server: {
    // Keep the browser's Host header so the API builds share links with localhost:5173.
    proxy: Object.fromEntries(['/api', '/og', '/r/'].map((path) => [path, { target: 'http://127.0.0.1:8000', changeOrigin: false }])),
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
  },
})
