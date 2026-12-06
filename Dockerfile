# Repo-root Dockerfile so Railway finds it no matter what the root-directory
# setting is. It builds the FastAPI backend (in backend/) into the image.

FROM python:3.11-slim

# System libraries opencv (via rapidocr-onnxruntime) needs at runtime, or OCR
# crashes with "libGL.so.1: cannot open shared object file".
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgl1 \
        libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python deps first (better layer caching).
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the backend application code + skin-catalog data files.
COPY backend/ .

# Railway provides $PORT; default to 8000 for local `docker run`.
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
