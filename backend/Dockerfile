FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    OMP_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1 \
    SD_DB=/data/app.db

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app.py predict.py ./
COPY models/*.joblib models/
COPY reports/ reports/
COPY research/16d/importance.csv research/16d/
COPY research/16e/fairness.csv research/16e/

RUN useradd --system --uid 10001 app && mkdir -p /data && chown app /data
USER app
VOLUME ["/data"]
EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=5 \
  CMD python -c "import json,os,urllib.request,sys; sys.exit(json.load(urllib.request.urlopen(f'http://127.0.0.1:{os.getenv(\"PORT\",\"8000\")}/api/health',timeout=3))['status']!='ok')"

# PORT is set by hosts such as Render; defaults to 8000.
# Single worker: login rate limiting is kept in process memory.
CMD ["sh", "-c", "exec uvicorn app:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --proxy-headers --forwarded-allow-ips '*'"]
