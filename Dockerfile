FROM python:3.12-slim
WORKDIR /app
COPY server/requirements.txt server/requirements-postgres.txt /app/server/
RUN pip install --no-cache-dir -r /app/server/requirements.txt -r /app/server/requirements-postgres.txt
COPY server /app/server
COPY app/src/main/assets /app/app/src/main/assets
ENV VITALGUARD_DB=/data/vitalguard.sqlite3 VG_LIVE_SQLITE=/data/live.sqlite3 VG_HOSPITAL_DB=/data/hospital.sqlite3
RUN useradd --uid 10001 --create-home vg && mkdir -p /data && chown -R vg:vg /data /app
USER vg
VOLUME ["/data"]
EXPOSE 8080
CMD ["uvicorn","server.app:app","--host","0.0.0.0","--port","8080"]
