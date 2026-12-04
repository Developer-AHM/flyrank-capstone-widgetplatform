import os
from dotenv import load_dotenv

load_dotenv()

def require(name):
    value = os.getenv(name)
    if not value:
        raise ValueError(f"Missing required environment variable: {name}")
    return value

DATABASE_URL = require("DATABASE_URL")
SUPABASE_URL = require("SUPABASE_URL")
SUPABASE_KEY = require("SUPABASE_KEY")
PORT = int(os.getenv("PORT", "8000"))
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "http://localhost:8000")
RATE_LIMIT_IP = int(os.getenv("RATE_LIMIT_IP", "10"))
RATE_LIMIT_WIDGET = int(os.getenv("RATE_LIMIT_WIDGET", "30"))
RATE_WINDOW_SECONDS = int(os.getenv("RATE_WINDOW_SECONDS", "60"))
GEO_MODE = os.getenv("GEO_MODE", "real")
GEO_TIMEOUT_SECONDS = float(os.getenv("GEO_TIMEOUT_SECONDS", "2"))
NOTIFY_MODE = os.getenv("NOTIFY_MODE", "console")
NOTIFY_MAX_ATTEMPTS = int(os.getenv("NOTIFY_MAX_ATTEMPTS", "3"))
NOTIFY_BACKOFF_SECONDS = float(os.getenv("NOTIFY_BACKOFF_SECONDS", "1"))