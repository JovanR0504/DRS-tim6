import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // 5173 je adresa dozvoljena u CORS-u Engine-a (CLIENT_URL u .env)
    port: 5173,
    strictPort: true,
  },
})
