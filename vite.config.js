import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { loadDotEnv } from './server/env.js';

loadDotEnv();
const apiPort = Number.parseInt(process.env.PORT || '3001', 10) || 3001;

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    open: false,
    proxy: {
      '/api': {
        target: `http://localhost:${apiPort}`,
        changeOrigin: true,
      },
    },
  },
});
