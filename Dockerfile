FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY src ./src
COPY data ./data
COPY docker/entrypoint.sh /entrypoint.sh
COPY .env.docker.example /.env.docker.example

RUN addgroup --system app && adduser --system --ingroup app app \
    && chown -R app:app /app /entrypoint.sh /.env.docker.example \
    && chmod +x /entrypoint.sh

USER app

EXPOSE 8000

HEALTHCHECK --interval=20s --timeout=5s --retries=5 --start-period=30s \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).status==200 else 1)"

ENTRYPOINT ["/entrypoint.sh"]
