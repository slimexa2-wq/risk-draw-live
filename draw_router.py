"""11月风险异常抽查顺序 · 会议大屏与手机参与端实时同步后端 HTTP 适配层。"""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel

from config import DrawSettings
from service import DrawService

router = APIRouter()
_settings = DrawSettings.from_env()
_service = DrawService(_settings)

# Preserved module-level constants for external callers inspecting config.
DATA_DIR = _settings.data_dir
STATE_FILE = _settings.state_file
STATIC_DIR = _settings.static_dir
NAMES = list(_settings.branches)
SPIN_MS = _settings.spin_ms


class ClaimReq(BaseModel):
    branch: str
    id: str = ""


class DrawReq(BaseModel):
    branch: str
    rank: int | None = None
    spin_id: str = ""


@router.get("/draw")
def draw_root() -> RedirectResponse:
    return RedirectResponse(url="/draw/screen.html")


@router.get("/draw/screen.html")
@router.get("/screen.html")
def serve_screen() -> FileResponse:
    return FileResponse(
        _settings.static_dir / "screen.html",
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
    )


@router.get("/draw/participant.html")
@router.get("/participant.html")
def serve_participant() -> FileResponse:
    return FileResponse(
        _settings.static_dir / "participant.html",
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
    )


@router.get("/draw/qr.png")
def serve_qr() -> FileResponse:
    return FileResponse(
        _settings.static_dir / "qr_participant.png",
        media_type="image/png",
        headers={"Cache-Control": "no-cache"},
    )


@router.get("/draw/api/state")
def api_get_state() -> dict:
    return _service.get_state()


@router.post("/draw/api/claim")
def api_claim(req: ClaimReq) -> dict:
    return _service.claim(req.branch, client_id=req.id)


@router.post("/draw/api/draw")
def api_draw(req: DrawReq) -> dict:
    return _service.draw(req.branch, requested_rank=req.rank, spin_id=req.spin_id)


@router.post("/draw/api/reset")
def api_reset() -> dict:
    return _service.reset()
