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
        elif args[0] == "pg_restore":
            args[-2].write_bytes(args[-1].read_bytes())
        elif args[0] == "rclone":
            assert "PGPASSWORD" not in env
            assert env["RCLONE_CONFIG_ARCHIVES_TOKEN"] == "test-token"
            if "lsf" in args:
                return job.subprocess.CompletedProcess(args, 0, stdout="")
            if isinstance(args[-1], str):
                uploads.append(args[-1])
            else:
                assert args[-2] == uploads[-1]
                args[-1].write_bytes(b"broken" if corrupt else b"archive")

    monkeypatch.setattr(job.subprocess, "run", run)
    assert job.main() == int(corrupt)
    assert [url.split("/")[1] for url in uploads] == list(job.SOURCES)


@pytest.mark.parametrize("same", [True, False])
def test_compare_latest_only(monkeypatch, same):
    latest = "20261228T020000Z-abcdef012345.dump"

    def run(args, **kwargs):
        if args[0] == "pg_dump":
            args[-1].write_bytes(b"today")
        elif args[0] == "pg_restore":
            args[-2].write_bytes(args[-1].read_bytes())
        elif "lsf" in args:
            listing = latest + "\n20261227T020000Z-abcdef012345.dump\nmanual.dump"
            return job.subprocess.CompletedProcess(args, 0, stdout=listing)
        else:
            assert args[-2].endswith(latest)
            args[-1].write_bytes(b"today" if same else b"yesterday")

    monkeypatch.setattr(job.subprocess, "run", run)
    with job.tempfile.TemporaryDirectory() as work:
        result = Path(work) / "new.dump"
        result.write_bytes(b"today")
        assert job.unchanged("personal-hub", result, {}) is same
