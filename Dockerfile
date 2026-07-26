FROM node:22-alpine AS dashboard

WORKDIR /ui

COPY ui/package.json ui/package-lock.json ./
RUN npm ci
COPY ui ./
RUN npm run build

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml README.md ./
COPY app ./app
COPY --from=dashboard /ui/dist ./ui/dist
RUN pip install --no-cache-dir ".[binance,futu]"

RUN addgroup --system pineflow \
    && adduser --system --ingroup pineflow pineflow \
    && mkdir -p /app/data \
    && chown -R pineflow:pineflow /app

USER pineflow

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
