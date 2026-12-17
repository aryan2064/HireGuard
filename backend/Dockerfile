ARG RUNTIME=dependencies
FROM python:3.12-slim AS cpu
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch
FROM cpu AS dependencies
COPY backend/requirements.txt ./requirements.txt
RUN pip install --timeout 60 --no-cache-dir -r requirements.txt
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2', revision='1110a243fdf4706b3f48f1d95db1a4f5529b4d41', device='cpu').save_pretrained('/opt/minilm')"

# For offline updates RUNTIME may be a trusted, previously built HireGuard image.
FROM ${RUNTIME} AS classifier
WORKDIR /build
ENV OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2
COPY ml/train.py ml/check_investigations.py ml/bootstrap.py ./ml/
COPY ml/artifacts ./ml/artifacts
COPY backend/app ./backend/app
COPY demo/build_packets.py ./demo/
RUN python demo/build_packets.py --text-only && python ml/bootstrap.py

FROM ${RUNTIME}
WORKDIR /app
ENV HF_HUB_OFFLINE=1 HIREGUARD_EMBEDDING_MODEL=/opt/minilm
RUN --network=none python -c "from sentence_transformers import SentenceTransformer; assert SentenceTransformer('/opt/minilm',local_files_only=True,device='cpu').encode(['synthetic check']).shape == (1,384)"
RUN rm -rf /app/app /app/ml/artifacts
COPY backend/app ./app
COPY --from=classifier /build/ml/artifacts ./ml/artifacts
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--no-access-log", "--port", "8000"]
