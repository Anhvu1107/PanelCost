import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'
export default defineConfig({
  plugins: [vue(), tailwindcss()],
  server: {
    host: '127.0.0.1',
    strictPort: true,
    proxy: { '/api': process.env.API_PROXY || 'http://127.0.0.1:8000' },
  },
})
