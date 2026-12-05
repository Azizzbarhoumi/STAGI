import {defineConfig} from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  // NEXT_PUBLIC_DEMO_QUICK_LOGIN and FEATURE_AI_EXTRAS are the flag names of the conformance brief
  envPrefix: ['VITE_', 'NEXT_PUBLIC_', 'FEATURE_'],
  server: {port: 5173},
  preview: {port: 3000},
});
