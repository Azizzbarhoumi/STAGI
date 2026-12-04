import {defineConfig} from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  // the quick login reads the demo accounts from ../README.md
  server: {port: 5173, fs: {allow: ['..']}},
  preview: {port: 3000},
});
