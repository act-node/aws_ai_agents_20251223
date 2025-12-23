# Stage 1: Builder
FROM --platform=linux/arm64 python:3.11-slim AS builder

# Install system packages required for building and pip package installation
RUN apt-get update && apt-get install -y \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install dependencies into ~/.local
COPY app/requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Stage 2: Final runtime
FROM --platform=linux/arm64 python:3.11-slim

# Add required libraries for OpenCV
RUN apt-get update && apt-get install -y \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy dependencies from builder
COPY --from=builder /root/.local /root/.local

# Copy application code
COPY app/ ./app/

# Set PATH
ENV PATH=/root/.local/bin:$PATH
ENV PYTHONPATH=/app

# Environment
ARG APP_ENV=dev
ENV APP_ENV=${APP_ENV}

# Expose port
EXPOSE 8080

# Healthcheck
HEALTHCHECK --interval=30s --timeout=3s \
  CMD python -c "import urllib.request; \
  urllib.request.urlopen('http://localhost:8080/ping')"

# Run app
CMD ["python", "app/main.py"]
