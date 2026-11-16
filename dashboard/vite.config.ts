import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Bản build tĩnh nằm trong dist/ và được OGK-Server phục vụ tại https://localhost:8443.
// Không có tài nguyên nào tải từ mạng ngoài (ràng buộc C3): phông chữ đóng gói qua @fontsource.
export default defineConfig({
  plugins: [react()],
  base: "/",
  build: {
    outDir: "dist",
    assetsDir: "assets",
    sourcemap: false,
    chunkSizeWarningLimit: 900,
  },
  server: {
    proxy: { "/api": { target: "https://localhost:8443", secure: false } },
  },
});
