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
COPY scripts/start.sh scripts/start.sh
COPY --from=web /web/dist frontend/dist
RUN chmod +x scripts/start.sh
USER twiggy
CMD ["./scripts/start.sh"]
