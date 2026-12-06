"""Serve the built React app from the same server as the API (single deployment).

Looks for backend/static (or $STATIC_DIR) containing index.html. If it isn't
there (local backend-only development), nothing is mounted and the API works as before.
"""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

DEFAULT_DIR = Path(__file__).resolve().parent.parent / "static"


def mount_frontend(app: FastAPI, static_dir: Path | str | None = None) -> bool:
    root = Path(static_dir or os.getenv("STATIC_DIR") or DEFAULT_DIR).resolve()
    index = root / "index.html"
    if not index.is_file():
        return False

    if (root / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=root / "assets"), name="assets")

    # Registered last, so /health, /api/review and /docs always win.
    @app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    async def spa(path: str):
        if path.startswith("api/"):
            return JSONResponse({"detail": "Not Found"}, status_code=404)
        candidate = (root / path).resolve()
        if path and candidate.is_file() and root in candidate.parents:
            return FileResponse(candidate)  # e.g. favicon, robots.txt
        return FileResponse(index, headers={"Cache-Control": "no-cache"})  # SPA fallback

    return True