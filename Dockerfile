# Unified production Dockerfile (Frontend SPA + FastAPI Backend)
# Works out-of-the-box on Render, Railway, Fly.io, Cloud Run, or any Docker host.

FROM node:20-alpine AS frontend-builder

WORKDIR /frontend

COPY campus-safety-assistant/campusfix-ai/frontend/package*.json ./
RUN npm ci

ARG VITE_API_URL=""
ENV VITE_API_URL=$VITE_API_URL

COPY campus-safety-assistant/campusfix-ai/frontend/ ./
RUN npm run build


FROM python:3.11-slim

WORKDIR /app

COPY campus-safety-assistant/campusfix-ai/backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY campus-safety-assistant/campusfix-ai/backend/app/ ./backend/app/
COPY campus-safety-assistant/campusfix-ai/backend/__init__.py ./backend/
COPY campus-safety-assistant/campusfix-ai/ai/ ./ai/
COPY --from=frontend-builder /frontend/dist ./static

ENV PYTHONPATH=/app \
    STATIC_DIR=/app/static \
    DATA_DIR=/app/data

EXPOSE 8000

CMD ["sh", "-c", "uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
