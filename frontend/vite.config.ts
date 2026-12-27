import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'

const __dirname = path.dirname(fileURLToPath(import.meta.url))

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), 'AKKK_DEV_')
  const target = env.AKKK_DEV_API_TARGET || 'http://127.0.0.1:8000'

  return {
    plugins: [vue(), tailwindcss()],
    resolve: {
      alias: {
        '@shared': path.resolve(__dirname, '../shared'),
      },
      dedupe: ['vue'],
    },
    server: {
      host: '0.0.0.0',
      port: 5173,
      fs: {
        allow: ['..'],
      },
      proxy: {
        '/api': { target, changeOrigin: true },
        '/cdn': { target, changeOrigin: true },
        '/uploads': { target, changeOrigin: true },
        '/g': { target, changeOrigin: false },
        '/healthz': { target, changeOrigin: true },
      },
    },
  }
})
