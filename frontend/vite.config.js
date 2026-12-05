import { defineConfig } from 'vite';

// Dev proxy giữ API cùng origin với React; bản build do Python phục vụ trực tiếp.
export default defineConfig({
  // Relative assets để Live Server mở được cả /frontend/dist/index.html trong thư mục project.
  base: './',
  // Cố định URL chạy test; không tự nhảy sang cổng khác khi cổng đang bận.
  server: { host: '127.0.0.1', port: 5173, strictPort: true, proxy: { '/api': 'http://127.0.0.1:8765' } },
  // Tách renderer Three.js khỏi UI React để trình duyệt cache các thư viện độc lập.
  build: {
    outDir: 'dist',
    rollupOptions: {
      output: { manualChunks: { three: ['three', 'three/addons/controls/OrbitControls.js'], react: ['react', 'react-dom/client'] } },
    },
  },
});
