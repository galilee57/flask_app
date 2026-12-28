"""Export the private Railway databases to separate Google Drive archives."""
import datetime
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
from urllib.parse import unquote, urlsplit
from uuid import uuid4


SOURCES = {
    "personal-hub": ("HUB_DATABASE_URL", "postgres-7yh.railway.internal", "personal_hub"),
    "flask-app": ("PORTFOLIO_DATABASE_URL", "postgres.railway.internal", "railway"),
}


def database_environment(source):
    variable, expected_host, expected_database = source
    uri = urlsplit(os.environ[variable])
    database = unquote(uri.path.removeprefix("/"))
    if uri.hostname != expected_host or database != expected_database:
        raise ValueError("Unexpected database source")
    return {
        "PATH": os.environ["PATH"],
        "PGHOST": expected_host,
        "PGPORT": str(uri.port or 5432),
        "PGDATABASE": database,
        "PGUSER": unquote(uri.username or ""),
        "PGPASSWORD": unquote(uri.password or ""),
        "PGCONNECT_TIMEOUT": "10",
        "PGOPTIONS": "-c default_transaction_read_only=on",
        "PGSSLMODE": "require",
    }


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def backup(name, source, drive_env, date):
    with tempfile.TemporaryDirectory() as work:
        result = Path(work) / f"{date}-{uuid4().hex[:12]}.dump"
        subprocess.run(
            ["pg_dump", "--format=custom", "--compress=6", "--no-owner",
             "--no-privileges", "--lock-wait-timeout=5s", "--file", result],
            env=database_environment(source), timeout=900, check=True,
        )
        with open(os.devnull, "wb") as silence:
            subprocess.run(
                ["pg_restore", "--file=-", result],
                env={"PATH": os.environ["PATH"]}, stdout=silence, timeout=180, check=True,
            )
        url = f"archives:database-backups/{name}/{result.name}"
        remote = Path(work) / "downloaded.dump"
        for origin, target in [(result, url), (url, remote)]:
            subprocess.run(
                ["rclone", "--config", os.devnull, "copyto", "--immutable",
                 "--retries", "3", origin, target],
                env=drive_env, timeout=600, check=True,
            )
        digest = file_hash(result)
        if file_hash(remote) != digest:
            raise ValueError("Uploaded archive checksum mismatch")
        print(f"{name}: verified {result.name} ({result.stat().st_size} bytes, SHA-256 {digest})", flush=True)


def main():
    drive_env = {
        "PATH": os.environ["PATH"],
        "RCLONE_CONFIG_ARCHIVES_TYPE": "drive",
        "RCLONE_CONFIG_ARCHIVES_SCOPE": "drive.file",
        "RCLONE_CONFIG_ARCHIVES_TOKEN": os.environ["DRIVE_TOKEN"],
    }
    date = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    failures = []
    for name, source in SOURCES.items():
        try:
            backup(name, source, drive_env, date)
        except (KeyError, OSError, ValueError, subprocess.SubprocessError) as error:
            print(f"{name}: backup failed ({type(error).__name__})", flush=True)
            failures.append(name)
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
