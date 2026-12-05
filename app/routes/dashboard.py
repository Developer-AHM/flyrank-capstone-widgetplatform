from pathlib import Path

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse

from app.routes.deps import current_user
from app.services import dashboard as service

router = APIRouter(prefix="/dashboard", tags=["dashboard (owner)"])

PAGE = Path(__file__).resolve().parent.parent / "static" / "dashboard.html"


@router.get("/submissions", summary="My submissions, newest first")
def submissions(
    widget_id: str | None = Query(default=None, max_length=40),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user=Depends(current_user),
):
    return service.list_submissions(user.id, widget_id, limit, offset)


@router.get("/stats", summary="Counts over time, per widget, per country")
def stats(user=Depends(current_user)):
    return service.stats(user.id)


@router.get("/", summary="Simple dashboard page", include_in_schema=False)
def page():
    return FileResponse(PAGE, media_type="text/html")