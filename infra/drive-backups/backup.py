"""Export the private Railway databases to separate Google Drive archives."""
import datetime
import hashlib
import os
from pathlib import Path
import re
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


def content_hash(archive):
    # Stable psql guard for comparison only. Never execute this SQL.
    sql = archive.with_suffix(".sql")
    subprocess.run(
        ["pg_restore", "--restrict-key=CompareOnly", "--file", sql, archive],
        env={"PATH": os.environ["PATH"]}, timeout=180, check=True,
    )
    return file_hash(sql)


def unchanged(name, result, drive_env):
    current = content_hash(result)
    folder = f"archives:database-backups/{name}"
    command = ["rclone", "--config", os.devnull]
    listing = subprocess.run(
        [*command, "lsf", "--files-only", folder], env=drive_env,
        timeout=120, check=True, stdout=subprocess.PIPE, text=True,
    )
    latest = max((
        entry for entry in listing.stdout.splitlines()
        if re.fullmatch(r"[0-9]{8}T[0-9]{6}Z-[a-f0-9]{12}\.dump", entry)
    ), default=None)
    if not latest:
        return False
    previous = result.parent / "previous.dump"
    subprocess.run(
        [*command, "copyto", f"{folder}/{latest}", previous],
        env=drive_env, timeout=600, check=True,
    )
    return current == content_hash(previous)


def backup(name, source, drive_env, date):
    with tempfile.TemporaryDirectory() as work:
        result = Path(work) / f"{date}-{uuid4().hex[:12]}.dump"
        subprocess.run(
            ["pg_dump", "--format=custom", "--compress=6", "--no-owner",
             "--no-privileges", "--lock-wait-timeout=5s", "--file", result],
            env=database_environment(source), timeout=900, check=True,
        )
        try:
            if unchanged(name, result, drive_env):
                print(f"{name}: unchanged, skipped upload", flush=True)
                return
        except subprocess.SubprocessError:
            # Preserve a new copy if the previous archive cannot be checked.
            content_hash(result)
            print(f"{name}: comparison unavailable, uploading", flush=True)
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
