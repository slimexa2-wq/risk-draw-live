"""Standalone FastAPI ASGI entrypoint for risk-draw-live."""

from __future__ import annotations

from fastapi import FastAPI

from draw_router import router

app = FastAPI(title="Risk Draw Live", version="2.0.0")
app.include_router(router)
