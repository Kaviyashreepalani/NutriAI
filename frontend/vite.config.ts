import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';
import net from 'net';

let detectedPort = 8001;

function probePort(port: number): Promise<boolean> {
  return new Promise((resolve) => {
    const s = new net.Socket();
    s.setTimeout(150);
    s.on('connect', () => { s.destroy(); resolve(true); });
    s.on('error', () => { s.destroy(); resolve(false); });
    s.on('timeout', () => { s.destroy(); resolve(false); });
    s.connect(port, '127.0.0.1');
  });
}

// Check which backend port (8001 or 8000) is running
const checkBackendPort = async () => {
  if (await probePort(8001)) {
    detectedPort = 8001;
  } else if (await probePort(8000)) {
    detectedPort = 8000;
  }
};
checkBackendPort();
setInterval(checkBackendPort, 3000);

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],

  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },

  server: {
    port: 3000,
    strictPort: false,
    host: true,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true,
        router: () => `http://127.0.0.1:${detectedPort}`,
      },
    },
  },

  build: {
    chunkSizeWarningLimit: 1200,
  },

  // Vitest config (kept alongside Vite config)
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: ['./src/tests/setup.ts'],
  },
});
