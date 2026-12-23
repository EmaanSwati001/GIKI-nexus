import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Backend the dev server proxies to (override with VITE_API_TARGET)
const API_TARGET = process.env.VITE_API_TARGET || 'http://127.0.0.1:8000';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    host: true,
    proxy: {
      '/api': {
        target: API_TARGET,
        changeOrigin: true,
      },
      '/health': {
        target: API_TARGET,
        changeOrigin: true,
      },
      '/docs': {
        target: API_TARGET,
        changeOrigin: true,
      },
      '/redoc': {
        target: API_TARGET,
        changeOrigin: true,
      },
      '/openapi.json': {
        target: API_TARGET,
        changeOrigin: true,
      },
    }
  }
});
