import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Vite refuza pe Windows orice cale care contine "~" (protectie pentru numele
// scurte 8.3), iar proiectul sta sub "~FACULTATE". Serverul de dezvoltare
// asculta doar pe localhost, asa ca relaxam verificarea doar in acest caz.
const tildeInPath = process.platform === "win32" && process.cwd().includes("~");

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    fs: { strict: !tildeInPath },
    proxy: {
      // API_PROXY permite un al doilea backend (de ex. pentru verificare) fără să-l oprești pe primul.
      "/api": process.env.API_PROXY ?? "http://127.0.0.1:8000",
    },
  },
});
