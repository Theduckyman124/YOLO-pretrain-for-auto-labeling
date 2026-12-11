import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vitest/config'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
      '@vue/test-utils': fileURLToPath(
        new URL('./node_modules/@vue/test-utils', import.meta.url),
      ),
      'vue-router': fileURLToPath(new URL('./node_modules/vue-router', import.meta.url)),
      vue: fileURLToPath(new URL('./node_modules/vue', import.meta.url)),
    },
  },
  server: {
    host: '0.0.0.0',
    port: 5173,
    strictPort: true,
    watch: {
      usePolling: process.env.CHOKIDAR_USEPOLLING === 'true',
      interval: Number(process.env.CHOKIDAR_INTERVAL || 300),
    },
    fs: {
      allow: ['..'],
    },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    include: ['../tests/frontend/**/*.spec.ts', 'src/**/*.spec.ts'],
  },
})
