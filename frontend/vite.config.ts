import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      // 127.0.0.1, not localhost: Node may resolve localhost to IPv6, where the API doesn't listen
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
