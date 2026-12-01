"""Synthetic backend. It contains no real credentials or external network calls."""

import asyncio

from fastapi import FastAPI, Request

app = FastAPI(title="SRO Synthetic Upstream")


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/api/items")
async def items():
    await asyncio.sleep(0.01)  # repeatable, small upstream latency for the load profile
    return [
        {"id": 1, "name": "Keyboard"},
        {"id": 2, "name": "Mouse"},
        {"id": 3, "name": "Monitor"},
    ]


@app.get("/api/inspect")
async def inspect(request: Request):
    return {
        "authorization": request.headers.get("authorization"),
        "cookie": request.headers.get("cookie"),
        "x_forwarded_for": request.headers.get("x-forwarded-for"),
    }


@app.get("/internal/secret")
async def internal_secret():
    # A fixed fake value makes the SSRF demonstration safe and reproducible.
    return {"training_secret": "SRO_DEMO_ONLY_INTERNAL_VALUE"}
