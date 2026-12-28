FROM postgres:18-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates rclone python3 \
    && apt-get clean
COPY backup.py /usr/local/bin/backup.py
USER postgres
ENTRYPOINT ["python3", "/usr/local/bin/backup.py"]
