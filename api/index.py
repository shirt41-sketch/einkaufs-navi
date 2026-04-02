import sys
import os

# Add backend to Python path so imports work in Vercel serverless
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

# Use /tmp for SQLite on Vercel (only writable directory)
os.environ.setdefault("DATABASE_URL", "sqlite:////tmp/einkaufs_navi.db")

from app.main import app, startup

# Run seeding on cold start
try:
    startup()
except Exception:
    pass

# Vercel expects a variable named `app` or `handler`
handler = app
