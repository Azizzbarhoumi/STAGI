# Image of the AI module, built from ./ai_module without changing that folder.
# Only code, config, data and the committed replay cache are copied (no .env, no personal CV):
# see ai.Dockerfile.dockerignore.
FROM python:3.13-slim
WORKDIR /ai_module
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY config ./config
COPY data ./data
COPY cache ./cache
EXPOSE 8001
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
