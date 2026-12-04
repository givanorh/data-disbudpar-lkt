FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASK_APP=kinerja \
    KINERJA_DB=/data/kinerja.db \
    KINERJA_DI_BALIK_PROXY=1

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY kinerja ./kinerja
COPY templates ./templates
COPY assets ./assets
COPY data ./data

RUN useradd --system --uid 10001 --home /app kinerja \
    && mkdir -p /data \
    && chown kinerja /data
USER kinerja

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
    CMD python -c "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2).status == 200 else 1)"

# Satu proses dengan 4 thread: cukup untuk beban situs ini dan menjaga
# pembatas percobaan masuk tetap berbagi memori.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "4", "--timeout", "30", "kinerja.wsgi:app"]
