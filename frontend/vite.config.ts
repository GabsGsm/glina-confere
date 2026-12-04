import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Em desenvolvimento, /api vai para o FastAPI local (uvicorn na porta 8000).
// Em produção (Vercel), frontend e API ficam na mesma origem: não há CORS.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/ml': 'http://127.0.0.1:8000',
    },
  },
})
