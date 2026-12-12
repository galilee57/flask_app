"""Reconcile the public and portfolio index files with the published corpus."""
import fcntl
import os
import threading
from pathlib import Path


def rebuild_if_changed():
    from app.core import rag
    from app.realizations import public_search

    rag.build_index(if_stale=True)
    rag.write_index(public_search.public_documents(), public_search.index_path(), if_stale=True)


def start(app):
    from app.core import rag

    def reconcile():
        with app.app_context():
            path = Path(rag.index_path())
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.with_suffix(".lock").open("a") as lock:
                while True:
                    try:
                        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except BlockingIOError:
                        pause.wait(15)
                        continue
                    try:
                        rebuild_if_changed()
                    except Exception:
                        app.logger.exception("Published corpus indexing failed")
                    finally:
                        fcntl.flock(lock, fcntl.LOCK_UN)
                    pause.wait(15)

    if os.environ.get("CATALOG_READER_DATABASE_URL"):
        pause = threading.Event()
        threading.Thread(target=reconcile, name="published-index", daemon=True).start()
