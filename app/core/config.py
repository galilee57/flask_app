import os
from pathlib import Path
from dotenv import load_dotenv

# Répertoires robustes (pas de chemins relatifs)
BASE_DIR = Path(__file__).resolve().parent.parent           # .../flask_app/app
PROJECT_DIR = BASE_DIR.parent                        # .../flask_app
load_dotenv(PROJECT_DIR / ".env")

INSTANCE_DIR = Path(
    os.environ.get("FLASK_INSTANCE_PATH", PROJECT_DIR / "instance")
).expanduser().resolve()  # .../flask_app/instance
LOGS_DIR = PROJECT_DIR / "logs"

def _db_uri_from_env(default_path: Path) -> str:
    """DATABASE_URL si présent (Postgres, MySQL, etc.), sinon SQLite dans instance/."""
    url = os.getenv("DATABASE_URL")
    if url:    # ex: "sqlite:////home/USER/flask_app/instance/charts.db" ou postgres://...
        if url.startswith("postgres://"):
            url = "postgresql+psycopg://" + url[len("postgres://"):]
        elif url.startswith("postgresql://"):
            url = "postgresql+psycopg://" + url[len("postgresql://"):]
        return url
    return f"sqlite:///{default_path.resolve()}"

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    DEBUG = False
    TESTING = False
    ENV = "production"
    API_BASE_URL = ""                        # utilisé par tes templates
    SQLALCHEMY_DATABASE_URI = _db_uri_from_env(INSTANCE_DIR / "database.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD_HASH = os.getenv("ADMIN_PASSWORD_HASH")
    ADMIN_API_TOKEN = os.getenv("ADMIN_API_TOKEN")
    RAG_EMBEDDING_PROVIDER = os.getenv("RAG_EMBEDDING_PROVIDER", "local")
    RAG_EMBEDDING_BASE_URL = os.getenv("RAG_EMBEDDING_BASE_URL", "http://127.0.0.1:8082/v1")
    RAG_INDEX_PATH = os.getenv("RAG_INDEX_PATH")
    PRO_SEARCH_INDEX_PATH = os.getenv("PRO_SEARCH_INDEX_PATH")
    PRO_SEARCH_MIN_SCORE = float(os.getenv("PRO_SEARCH_MIN_SCORE", "0.48"))
    PRO_SEARCH_TRUST_RAILWAY_PROXY = os.getenv("PRO_SEARCH_TRUST_RAILWAY_PROXY") == "1"
    PRO_SEARCH_SUMMARY_URL = os.getenv("PRO_SEARCH_SUMMARY_URL")
    PRO_SEARCH_SUMMARY_MODEL = os.getenv("PRO_SEARCH_SUMMARY_MODEL", "qwen3.5:latest")
    PRO_SEARCH_MAIL_KEY = os.getenv("PRO_SEARCH_MAIL_KEY")
    PRO_SEARCH_MAIL_FROM = os.getenv("PRO_SEARCH_MAIL_FROM")
    PRO_SEARCH_MAIL_TO = os.getenv("PRO_SEARCH_MAIL_TO")
    PRO_SEARCH_ADMIN_URL = os.getenv("PRO_SEARCH_ADMIN_URL")
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "disabled")
    LLM_LOCAL_BASE_URL = os.getenv("LLM_LOCAL_BASE_URL", "http://127.0.0.1:8081/v1")
    LLM_LOCAL_MODEL = os.getenv("LLM_LOCAL_MODEL", "lfm3-1.7b")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL")
    REQUIRE_ADMIN_API_TOKEN = True
    MAX_CONTENT_LENGTH = 1 * 1024 * 1024
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = False
    TODOLIST_DATA_PATH = os.getenv("TODOLIST_DATA_PATH")
    PATTERN_STORAGE_DIR = os.getenv("PATTERN_STORAGE_DIR")
    SNAKE_DQN_PATH = os.getenv("SNAKE_DQN_PATH")
    GPT_MODELS_DIR = os.getenv("GPT_MODELS_DIR") or str(BASE_DIR / "projects/gpt_from_scratch/models")
    SESSION_TTL_SECONDS = 86400
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    CONTAINER_MODE = os.getenv("CONTAINER_MODE") == "true"

    # Flask-FlatPages
    FLATPAGES_ROOT = str(BASE_DIR / "main/content")
    FLATPAGES_EXTENSION = ".md"
    FLATPAGES_MARKDOWN_EXTENSIONS = ["fenced_code", "codehilite", "tables", "toc", "smarty"]
    FLATPAGES_AUTO_RELOAD = False

class DevConfig(Config):
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-key")
    DEBUG = True
    ENV = "development"
    REQUIRE_ADMIN_API_TOKEN = False
    FLATPAGES_AUTO_RELOAD = True
    API_BASE_URL = "http://127.0.0.1:5000/projects/todolist"

class ProdConfig(Config):
    DEBUG = False
    ENV = "production"
    SESSION_COOKIE_SECURE = True
    API_BASE_URL = "/projects/todolist"      # même domaine que Flask en prod

class TestingConfig(Config):
    SECRET_KEY = "test-secret-key"
    TESTING = True
    PRO_SEARCH_SUMMARY_URL = None
    ENV = "testing"
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    ADMIN_API_TOKEN = "test-admin-token"
    REQUIRE_ADMIN_API_TOKEN = True

def get_config(name: str | None = None):
    """Return an explicit configuration, defaulting to the safe production mode."""
    if not name:
        name = os.getenv("FLASK_CONFIG", "production")
    mapping = {
        "development": DevConfig,
        "production": ProdConfig,
        "testing": TestingConfig,
    }
    try:
        return mapping[name]
    except KeyError as exc:
        raise ValueError(f"Configuration Flask inconnue: {name}") from exc
