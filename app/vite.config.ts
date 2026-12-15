import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// content/ lives next to app/ so the question bank stays editable without touching code
export default defineConfig({
  plugins: [react()],
  server: { fs: { allow: ['..'] } },
})
