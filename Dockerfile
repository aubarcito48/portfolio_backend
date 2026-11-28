# syntax=docker/dockerfile:1
FROM python:3.14.3-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DJANGO_SETTINGS_MODULE=config.settings_docker \
    DJANGO_ENVIRONMENT=production \
    DJANGO_DEBUG=False
WORKDIR /app

RUN groupadd --gid 10001 app \
    && useradd --uid 10001 --gid app --create-home app \
    && chown app:app /app
COPY requirements.txt ./
RUN python -m pip install -r requirements.txt

COPY --chown=app:app config/ config/
COPY --chown=app:app portfolio/ portfolio/
COPY --chown=app:app manage.py gunicorn.conf.py ./
USER app
# collectstatic does not connect to PostgreSQL. These are build-only placeholders.
RUN DJANGO_SECRET_KEY=static-build-only \
    DJANGO_ALLOWED_HOSTS=localhost \
    POSTGRES_DB=static_build POSTGRES_USER=static_build POSTGRES_PASSWORD=static-build-only \
    python manage.py collectstatic --noinput

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health/', timeout=4).close()"
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "2", "--timeout", "60"]
