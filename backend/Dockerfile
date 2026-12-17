# Backend container for Railway (and anywhere else).
# A Dockerfile is builder-agnostic: Railway uses it directly instead of
# Railpack/Nixpacks, so the build is predictable and the OCR system libraries
# are guaranteed to be present.

FROM python:3.11-slim

# System libraries that opencv (pulled in by rapidocr-onnxruntime) needs at
# RUNTIME on Linux. Without these the app builds but crashes the first time OCR
# runs, with: "ImportError: libGL.so.1: cannot open shared object file".
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgl1 \
        libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Upgrade pip first for a newer, more reliable dependency resolver.
RUN python -m pip install --upgrade pip

# Install Python dependencies first so Docker can cache this layer.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the backend (app code + the skin catalog data files).
COPY . .

# Railway provides $PORT at runtime; fall back to 8000 for local `docker run`.
# Shell form is used on purpose so ${PORT} is expanded.
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
