/// <reference types="vitest/config" />
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The FastAPI backend runs on :8000 in development. On Vercel both live on one origin.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    // Keep the browser's Host header so the API builds share links with localhost:5173.
    proxy: Object.fromEntries(['/api', '/og', '/r/'].map((path) => [path, { target: 'http://127.0.0.1:8000', changeOrigin: false }])),
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
  },
})
