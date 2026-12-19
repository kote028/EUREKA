FROM python:3.12-slim
WORKDIR /app
ARG NEURAL=0
COPY requirements*.txt .
RUN pip install --no-cache-dir -r requirements.txt && \
    if [ "$NEURAL" = "1" ]; then \
    pip install --no-cache-dir torch==2.10.0+cpu --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir -r requirements-ml.txt -r requirements-neural.txt; fi
COPY . .
RUN useradd -m scientist && mkdir -p state && chown scientist state
USER scientist
CMD ["uvicorn","eureka.api:app","--host","0.0.0.0","--no-access-log"]
