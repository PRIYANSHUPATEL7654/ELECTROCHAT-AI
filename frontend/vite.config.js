import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { readdirSync } from 'node:fs'
export default defineConfig({
  plugins: [react()],
  define: {
    __POSTERS__: JSON.stringify(readdirSync(new URL('./public/models/', import.meta.url))),
  },
})
