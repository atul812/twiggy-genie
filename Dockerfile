FROM node:22-bookworm-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm install --no-audit --no-fund
COPY frontend/ .
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 ENVIRONMENT=production
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN python -m pip install --no-cache-dir -r backend/requirements.txt && useradd --create-home twiggy
COPY backend/ backend/
COPY data/ data/
COPY alembic.ini ./
COPY --from=web /web/dist frontend/dist
USER twiggy
CMD ["sh","-ec","test -n \"$DATABASE_URL\" && python -m alembic upgrade head && python -m backend.seed && exec python -m uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
