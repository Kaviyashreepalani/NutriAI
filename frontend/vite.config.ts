import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';

const API_TARGET = process.env.NUTRIAI_API_URL || 'http://127.0.0.1:8001';

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { '@': path.resolve(__dirname, './src') } },
  server: {
    port: 5173,
    host: '127.0.0.1',
    proxy: { '/api': { target: API_TARGET, changeOrigin: true } },
  },
  preview: { port: 5173, proxy: { '/api': { target: API_TARGET, changeOrigin: true } } },
  build: {
    chunkSizeWarningLimit: 700,
    rollupOptions: {
      output: {
        manualChunks: {
          react: ['react', 'react-dom', 'react-router-dom'],
          charts: ['recharts'],
          i18n: ['i18next', 'react-i18next', 'i18next-browser-languagedetector'],
        },
      },
    },
  },
  test: { globals: true, environment: 'jsdom', setupFiles: ['./src/tests/setup.ts'] },
});
