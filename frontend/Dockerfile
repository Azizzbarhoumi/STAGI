# PFE Connect front end. Build context: the repository root.
FROM node:22-bookworm-slim
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
ARG VITE_API_URL=http://localhost:8000
ARG NEXT_PUBLIC_DEMO_QUICK_LOGIN=false
ARG FEATURE_AI_EXTRAS=false
ENV VITE_API_URL=$VITE_API_URL NEXT_PUBLIC_DEMO_QUICK_LOGIN=$NEXT_PUBLIC_DEMO_QUICK_LOGIN FEATURE_AI_EXTRAS=$FEATURE_AI_EXTRAS
RUN npm run build
EXPOSE 3000
CMD ["npx", "vite", "preview", "--host", "0.0.0.0", "--port", "3000", "--strictPort"]
