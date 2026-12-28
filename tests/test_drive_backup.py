import importlib.util
from pathlib import Path

import pytest


spec = importlib.util.spec_from_file_location(
    "drive_backup", Path(__file__).parents[1] / "infra/drive-backups/backup.py"
)
job = importlib.util.module_from_spec(spec)
spec.loader.exec_module(job)


@pytest.mark.parametrize("corrupt", [False, True])
def test_drive_backup(monkeypatch, corrupt):
    monkeypatch.setenv("DRIVE_TOKEN", "test-token")
    for key, host, db in job.SOURCES.values():
        monkeypatch.setenv(key, f"postgresql://user:pass@{host}/{db}")
    uploads = []

    def run(args, env, **kwargs):
        if args[0] == "pg_dump":
            assert "DRIVE_TOKEN" not in env
            args[-1].write_bytes(b"archive")
        elif args[0] == "rclone":
            assert "PGPASSWORD" not in env
            assert env["RCLONE_CONFIG_ARCHIVES_TOKEN"] == "test-token"
            if isinstance(args[-1], str):
                uploads.append(args[-1])
            else:
                assert args[-2] == uploads[-1]
                args[-1].write_bytes(b"broken" if corrupt else b"archive")

    monkeypatch.setattr(job.subprocess, "run", run)
    assert job.main() == int(corrupt)
    assert [url.split("/")[1] for url in uploads] == list(job.SOURCES)
