"""Single-origin distribution. Only the compiled static export is served."""

import os
import sqlite3
from . import archive
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from .api import app as api, archive_path


def build():
    editor = os.getenv("EDITOR_KEY", "")
    reader = os.getenv("READER_KEY", "")
    if min(len(editor), len(reader)) < 32 or editor == reader:
        raise RuntimeError("Set distinct workspace keys of at least 32 characters")
    root = Path("web/bundle")
    if not (root / "index.html").is_file():
        raise RuntimeError("Run ./ops/bundle.sh first")
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def headers(request: Request, call_next):
        if os.getenv("SHARED_DEMO") == "1" and request.url.path in [
            "/api/docs",
            "/api/redoc",
            "/api/openapi.json",
            "/api/metrics",
        ]:
            return Response(status_code=404)
        response = await call_next(request)
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Permissions-Policy"] = (
            "camera=(),microphone=(),geolocation=()"
        )
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        else:
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; worker-src 'self' blob:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
            )
        return response

    @app.get("/healthz")
    def health():
        if os.getenv("REQUIRE_ARCHIVE") == "1":
            try:
                if (
                    archive.info(archive_path)["papers"] != 50000
                    or not archive.browse(archive_path, "learning", limit=1)["items"]
                ):
                    return Response(status_code=503)
            except (sqlite3.Error, OSError, ValueError, KeyError):
                return Response(status_code=503)
        return {"status": "ready"}

    app.mount("/api", api)
    app.mount("/", StaticFiles(directory=root, html=True))
    return app


app = build()
