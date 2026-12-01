"""Two local reverse-proxy variants for before/after performance and security work.

The ``before`` variant intentionally models blocking I/O, an unbounded destination
parameter, and unsafe header forwarding. Bind it to loopback and use only with the
synthetic upstream in this repository. The ``after`` variant uses a fixed upstream,
an endpoint allowlist, a pooled async client, and a small forwarded-header allowlist.
"""

from __future__ import annotations

import os
import time
from contextlib import asynccontextmanager
from typing import Literal
from urllib.parse import urlsplit

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, Response

Variant = Literal["before", "after"]
ALLOWED_PATHS = frozenset({"api/items", "api/inspect"})
MAX_BODY_BYTES = 1024 * 1024


def _response(upstream: httpx.Response, *, secure: bool) -> Response:
    if secure:
        headers = {
            key: upstream.headers[key]
            for key in ("content-type", "cache-control")
            if key in upstream.headers
        }
    else:
        headers = {
            key: value
            for key, value in upstream.headers.items()
            if key not in {"content-length", "transfer-encoding", "connection"}
        }
    return Response(content=upstream.content, status_code=upstream.status_code, headers=headers)


def create_app(
    variant: Variant | None = None,
    upstream_url: str | None = None,
) -> FastAPI:
    selected = variant or os.getenv("SRO_PROXY_VARIANT", "after")
    if selected not in {"before", "after"}:
        raise ValueError("SRO_PROXY_VARIANT must be 'before' or 'after'.")
    upstream = (upstream_url or os.getenv("SRO_UPSTREAM_URL", "http://127.0.0.1:8091")).rstrip("/")

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        application.state.client = None
        if selected == "after":
            application.state.client = httpx.AsyncClient(
                timeout=httpx.Timeout(2.0),
                limits=httpx.Limits(max_connections=200, max_keepalive_connections=40),
                trust_env=False,
            )
        try:
            yield
        finally:
            if application.state.client is not None:
                await application.state.client.aclose()

    app = FastAPI(title="SRO Reverse Proxy Training Service", lifespan=lifespan)
    app.state.variant = selected
    app.state.upstream_url = upstream

    if selected == "after":
        @app.middleware("http")
        async def security_headers(request: Request, call_next):
            response = await call_next(request)
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["Referrer-Policy"] = "no-referrer"
            response.headers["Content-Security-Policy"] = (
                "default-src 'none'; base-uri 'none'; frame-ancestors 'none'; object-src 'none'; "
                "form-action 'none'; script-src 'none'; style-src 'none'; img-src 'none'; "
                "connect-src 'self'; worker-src 'none'; manifest-src 'none'"
            )
            response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
            response.headers["Cross-Origin-Embedder-Policy"] = "require-corp"
            response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
            response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
            response.headers["Cache-Control"] = "no-store"
            return response

    @app.get("/", response_class=HTMLResponse)
    async def index() -> str:
        return (
            "<h1>SRO Reverse Proxy</h1><p>Local training service.</p>"
            '<ul><li><a href="/proxy/api/items">Synthetic catalogue</a></li>'
            '<li><a href="/proxy/api/inspect">Header inspection</a></li>'
            '<li><a href="/proxy/internal/secret">Blocked internal route</a></li></ul>'
        )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "variant": selected}

    @app.api_route("/proxy/{path:path}", methods=["GET", "POST"])
    async def proxy(path: str, request: Request) -> Response:
        if selected == "after":
            if path not in ALLOWED_PATHS:
                raise HTTPException(status_code=403, detail="Upstream path is not allowed")
            if path == "api/inspect" and request.client and request.client.host not in {"127.0.0.1", "::1"}:
                raise HTTPException(status_code=403, detail="Header inspection is local-only")
            if "target" in request.query_params:
                raise HTTPException(status_code=400, detail="The upstream destination is server-configured")
            if int(request.headers.get("content-length", "0") or "0") > MAX_BODY_BYTES:
                raise HTTPException(status_code=413, detail="Request body is too large")
            destination = f"{upstream}/{path}"
            forwarded_headers = {}
            for key in ("accept", "content-type"):
                if key in request.headers:
                    forwarded_headers[key] = request.headers[key]
            if request.client:
                forwarded_headers["x-forwarded-for"] = request.client.host
            query = list(request.query_params.multi_items())
            body = await request.body()
            try:
                result = await app.state.client.request(
                    request.method,
                    destination,
                    params=query,
                    content=body,
                    headers=forwarded_headers,
                )
            except httpx.HTTPError:
                raise HTTPException(status_code=502, detail="Configured upstream is unavailable") from None
            return _response(result, secure=True)

        # Deliberate defects: a user chooses the destination, client credentials and
        # forwarding headers pass through, and blocking HTTP I/O runs on the event loop.
        destination = request.query_params.get("target") or f"{upstream}/{path}"
        parsed = urlsplit(destination)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise HTTPException(status_code=400, detail="Invalid target URL")
        query = [(key, value) for key, value in request.query_params.multi_items() if key != "target"]
        forwarded_headers = {
            key: value
            for key, value in request.headers.items()
            if key not in {"host", "content-length", "connection"}
        }
        body = await request.body()
        try:
            time.sleep(0.005)  # represents synchronous audit work in the event loop
            with httpx.Client(timeout=2.0, trust_env=False) as client:
                result = client.request(
                    request.method,
                    destination,
                    params=query,
                    content=body,
                    headers=forwarded_headers,
                )
        except httpx.HTTPError:
            raise HTTPException(status_code=502, detail="Upstream request failed") from None
        return _response(result, secure=False)

    return app


app = create_app()
