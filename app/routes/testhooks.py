from fastapi import APIRouter, HTTPException

from app import config
from app.services import geo, notify

router = APIRouter(prefix="/_test", tags=["test hooks (mock mode only)"])


def require_mock():
    if config.GEO_MODE != "mock":
        raise HTTPException(status_code=404, detail="Not found")


@router.post("/geo/{provider}/{state}")
def set_provider(provider: str, state: str):
    require_mock()
    target = {"a": geo.mock_a, "b": geo.mock_b}.get(provider)
    if target is None or state not in ("up", "down"):
        raise HTTPException(status_code=400, detail="use /geo/a|b/up|down")
    target.up = state == "up"
    return {"provider": provider, "up": target.up}


@router.post("/notify/{state}")
def set_notify(state: str):
    require_mock()
    if state not in ("ok", "fail"):
        raise HTTPException(status_code=400, detail="use /notify/ok|fail")
    notify.sender.fail = state == "fail"
    return {"fail": notify.sender.fail}