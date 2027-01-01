# Stage 1: Build Telegram Mini App (React + Vite)
FROM node:22-slim AS webapp-builder
WORKDIR /app/webapp
COPY webapp/package*.json ./
RUN npm ci --no-audit --no-fund
COPY webapp/ ./
RUN npm run build

# Stage 2: Python FastAPI + aiogram 3 runtime
FROM python:3.12-slim
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r ./backend/requirements.txt

COPY backend/app ./backend/app
COPY --from=webapp-builder /app/webapp/dist ./webapp/dist

WORKDIR /app/backend
EXPOSE 8000

CMD ["python", "-m", "app.main"]
