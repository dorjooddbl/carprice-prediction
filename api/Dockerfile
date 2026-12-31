# Төслийн үндсэн хавтаснаас: docker build -f api/Dockerfile -t takh-api .
FROM python:3.12-slim
# LightGBM-д libgomp1 хэрэгтэй
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
COPY api/requirements.txt api/requirements.txt
RUN pip install --no-cache-dir -r api/requirements.txt
COPY src src
COPY models models
COPY api/server.py api/server.py
# Үнэгүй сервер 0.1 CPU-тэй тул олон урсгал зөвхөн саатуулна
ENV OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONUNBUFFERED=1
RUN python -m compileall -q api src && useradd --no-create-home app
USER app
CMD ["sh", "-c", "exec uvicorn server:app --app-dir api --host 0.0.0.0 --port ${PORT:-8000}"]
