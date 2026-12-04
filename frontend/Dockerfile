# STAGI front end. Build context: the repository root (the quick login reads README.md).
FROM node:22-bookworm-slim
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY README.md /app/README.md
COPY frontend/ ./
ARG VITE_API_URL=http://localhost:8000
ARG VITE_DEMO_QUICK_LOGIN=false
ENV VITE_API_URL=$VITE_API_URL VITE_DEMO_QUICK_LOGIN=$VITE_DEMO_QUICK_LOGIN
RUN npm run build
EXPOSE 3000
CMD ["npx", "vite", "preview", "--host", "0.0.0.0", "--port", "3000", "--strictPort"]
