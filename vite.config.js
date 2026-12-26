import { defineConfig } from 'vite'

export default defineConfig({
  base: './',
  server: { watch: { ignored: ['**/.work/**', '**/release/**', '**/test-results/**'] } },
  build: { chunkSizeWarningLimit: 750 },
})
