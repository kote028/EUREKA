FROM node:22-slim AS ui
WORKDIR /app/web
COPY web/package*.json ./
RUN npm ci
COPY web/ ./
RUN NEXT_TELEMETRY_DISABLED=1 NEXT_PUBLIC_API=/api EUREKA_BUNDLE=1 npm run build

FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m scientist && mkdir /app/state && chown scientist /app/state
COPY eureka/ eureka/
COPY ontology/ ontology/
COPY data/ data/
COPY results/ results/
COPY --from=ui /app/web/bundle/ web/bundle/
USER scientist
CMD ["uvicorn","eureka.deploy:app","--host","0.0.0.0","--port","8000","--no-access-log","--no-proxy-headers","--limit-concurrency","32"]
