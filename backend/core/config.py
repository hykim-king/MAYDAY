import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
DB_USER = os.getenv("DB_USER", "")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_DSN = os.getenv("DB_DSN") or (
    f"{os.getenv('DB_HOST', 'localhost')}:{os.getenv('DB_PORT', '1521')}/"
    f"{os.getenv('DB_SERVICE', 'FREEPDB1')}"
)
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
