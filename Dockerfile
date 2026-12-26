# One image that serves the web app and the API together (used by free hosts such as Render).
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 APP_ENV=production WEB_DIST_DIR=/app/web LOCAL_STORAGE_DIR=/tmp/nutriai
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=web /web/dist /app/web
RUN useradd --create-home nutriai
USER nutriai
EXPOSE 8080
# Updates the database, then starts. Both steps are safe to repeat.
CMD ["sh", "-c", "alembic upgrade head && python -m app.seed.load && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
