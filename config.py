import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "sweeplogic-dev-key")
    DEBUG = os.getenv("FLASK_DEBUG", "true").lower() == "true"
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", 5000))
    GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
    DEFAULT_STALE_DAYS = int(os.getenv("STALE_DAYS", 90))
    DEFAULT_SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", 0.8))
    DEFAULT_MIN_SCORE = int(os.getenv("MIN_SCORE", 60))
    DEFAULT_IGNORE_LABELS = ["pinned", "security", "critical"]
    DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
    SCANS_FILE = os.path.join(DATA_DIR, "scans.json")
