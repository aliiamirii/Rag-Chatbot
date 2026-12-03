"""Django settings for the local RAG chatbot.

All tunables are read from environment variables (see `.env.example`).
"""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_str(name: str, default: str) -> str:
    return os.environ.get(name, default)


def env_bool(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_int(name: str, default: int) -> int:
    return int(os.environ.get(name, default))


def env_float(name: str, default: float) -> float:
    return float(os.environ.get(name, default))


def env_list(name: str, default: str) -> list[str]:
    return [item.strip() for item in env_str(name, default).split(",") if item.strip()]


def env_path(name: str, default: str) -> Path:
    path = Path(env_str(name, default))
    return path if path.is_absolute() else (BASE_DIR / path).resolve()


SECRET_KEY = env_str("DJANGO_SECRET_KEY", "dev-insecure-change-me")
DEBUG = env_bool("DJANGO_DEBUG", True)
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "documents",
    "rag",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
        # Ingestion runs in worker threads; wait for locks instead of failing.
        "OPTIONS": {"timeout": 20},
    }
}

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

MEDIA_ROOT = BASE_DIR / "media"
MEDIA_URL = "media/"

# --- Uploads ---------------------------------------------------------------
MAX_UPLOAD_MB = env_int("MAX_UPLOAD_MB", 50)
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024
# Let large uploads stream to a temp file instead of being refused by Django.
DATA_UPLOAD_MAX_MEMORY_SIZE = None
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024

# --- REST framework ----------------------------------------------------------
REST_FRAMEWORK = {
    # Local single-user app: no auth, and no session auth means no CSRF checks.
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    "UNAUTHENTICATED_USER": None,
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "EXCEPTION_HANDLER": "config.exceptions.api_exception_handler",
}

# --- CORS (dev uses the Vite proxy; this is a safety net) --------------------
CORS_ALLOWED_ORIGINS = env_list(
    "CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
)

# --- RAG / Ollama ------------------------------------------------------------
OLLAMA_HOST = env_str("OLLAMA_HOST", "http://localhost:11434")
EMBED_MODEL = env_str("EMBED_MODEL", "all-minilm")
CHAT_MODEL = env_str("CHAT_MODEL", "gemma4:e2b")
CHROMA_DIR = env_path("CHROMA_DIR", "./chroma_db")
CHROMA_COLLECTION = env_str("CHROMA_COLLECTION", "documents")
CHUNK_SIZE = env_int("CHUNK_SIZE", 600)
CHUNK_OVERLAP = env_int("CHUNK_OVERLAP", 100)
EMBED_BATCH_SIZE = env_int("EMBED_BATCH_SIZE", 32)
TOP_K = env_int("TOP_K", 4)
MAX_DISTANCE = env_float("MAX_DISTANCE", 0.6)
CHAT_TEMPERATURE = env_float("CHAT_TEMPERATURE", 0.1)
CHAT_HISTORY_MESSAGES = env_int("CHAT_HISTORY_MESSAGES", 6)
INGESTION_WORKERS = env_int("INGESTION_WORKERS", 2)
EMBED_TIMEOUT = env_float("EMBED_TIMEOUT", 120.0)  # seconds per embedding request
CHAT_TIMEOUT = env_float("CHAT_TIMEOUT", 300.0)  # seconds; includes model load time

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {
        "rag": {"handlers": ["console"], "level": "INFO"},
        "documents": {"handlers": ["console"], "level": "INFO"},
    },
}
