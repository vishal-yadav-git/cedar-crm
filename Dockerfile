FROM node:22-alpine AS frontend
WORKDIR /build
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd -m app && mkdir -p /app /reports && chown -R app:app /app /reports
COPY --chown=app:app backend/ ./
COPY --from=frontend --chown=app:app /build/dist/ /app/frontend_static/
USER app
RUN python manage.py collectstatic --noinput
EXPOSE 8000
CMD ["gunicorn","config.wsgi:application","--bind","0.0.0.0:8000","--workers","2","--access-logfile","-","--timeout","60"]
