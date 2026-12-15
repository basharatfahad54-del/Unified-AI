"""Vercel Python Serverless Function entrypoint for Unified AI Humanizer.

Vercel loads a top-level ``app`` from a supported entrypoint. Re-exporting the
existing FastAPI application here keeps one normalized API for web, reports,
and all existing routes.
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.main import app  # noqa: E402,F401
