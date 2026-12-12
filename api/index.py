"""Vercel Python function entrypoint.

Vercel serves this file as a serverless function; it exposes the existing
FastAPI `app` from backend/main.py as an ASGI application. All /api/*
requests are rewritten here by vercel.json. The cached dataset
(data/dataset.json) is bundled via `functions.includeFiles` in vercel.json,
and backend/main.py resolves it relative to the repository root, so the
same code path works locally, in Docker, and on Vercel.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from backend.main import app  # noqa: E402,F401  (ASGI app for Vercel)
