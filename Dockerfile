# VitalGuard application container
FROM python:3.12-slim

WORKDIR /app

# Install Python dependencies first (leverages Docker layer caching)
COPY server/requirements.txt server/requirements-postgres.txt /app/server/
RUN pip install --no-cache-dir \
    -r /app/server/requirements.txt \
    -r /app/server/requirements-postgres.txt

# Copy application source and assets
COPY server /app/server
COPY app/src/main/assets /app/app/src/main/assets

# Runtime database paths
ENV VITALGUARD_DB=/data/vitalguard.sqlite3 \
    VG_LIVE_SQLITE=/data/live.sqlite3 \
    VG_HOSPITAL_DB=/data/hospital.sqlite3

# Create non-root user and prepare data directory
RUN useradd --uid 10001 --create-home vg \
    && mkdir -p /data \
    && chown -R vg:vg /data /app

USER vg

VOLUME ["/data"]
EXPOSE 8080

CMD ["uvicorn", "server.app:app", "--host", "0.0.0.0", "--port", "8080"]
