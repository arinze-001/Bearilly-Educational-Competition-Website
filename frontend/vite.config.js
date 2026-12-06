import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  envPrefix: ['VITE_', 'REACT_APP_'],
  server: {
    proxy: {
      '/api': {
        target: process.env.DJANGO_DEV_URL || 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
})
