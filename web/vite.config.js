import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// In dev, proxy API + terrain image to the local Flask server (port 8081).
// In production on Vercel these are same-origin, so no proxy is needed.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:8081',
      '/terrain.png': 'http://127.0.0.1:8081',
      '/tiles': 'http://127.0.0.1:8081',
    },
  },
})
