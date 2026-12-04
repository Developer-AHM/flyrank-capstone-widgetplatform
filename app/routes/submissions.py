import json

from fastapi import APIRouter, BackgroundTasks, Request, Response
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.schemas import SubmissionIn
from app.services import notify
from app.services import submissions as service

router = APIRouter(tags=["public submissions"])

MAX_BODY_BYTES = 10_000
CORS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Expose-Headers": "Retry-After",
}


def reply(status, body, background=None):
    return JSONResponse(status_code=status, content=body, headers=CORS, background=background)


async def read_limited(request):
    size = 0
    chunks = []
    async for chunk in request.stream():
        size += len(chunk)
        if size > MAX_BODY_BYTES:
            return None
        chunks.append(chunk)
    return b"".join(chunks)


@router.options("/submissions", summary="CORS preflight")
def preflight():
    return Response(
        status_code=204,
        headers={
            **CORS,
            "Access-Control-Allow-Methods": "POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Idempotency-Key",
            "Access-Control-Max-Age": "600",
        },
    )


@router.post("/submissions", summary="Submit a widget form")
async def create_submission(request: Request, background: BackgroundTasks):
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > MAX_BODY_BYTES:
        return reply(413, {"error": "Payload too large"})

    raw = await read_limited(request)
    if raw is None:
        return reply(413, {"error": "Payload too large"})

    try:
        parsed = json.loads(raw)
    except ValueError:
        return reply(400, {"error": "Body must be valid JSON"})

    try:
        payload = SubmissionIn.model_validate(parsed)
    except ValidationError as e:
        problems = "; ".join(
            f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}" for err in e.errors()
        )
        return reply(422, {"error": f"Invalid submission: {problems}"})

    if service.is_honeypot_hit(payload.data):
        return reply(201, {"id": 0})

    key = request.headers.get("idempotency-key")
    if key is not None and not (1 <= len(key) <= 100):
        return reply(400, {"error": "Idempotency-Key must be 1-100 characters"})

    ip = request.client.host if request.client else None

    try:
        row, created, widget_id = service.submit(
            payload.widget_id, payload.data, ip, key
        )
    except service.RateLimited as e:
        return JSONResponse(
            status_code=429,
            content={"error": "Too many requests, slow down"},
            headers={**CORS, "Retry-After": str(e.retry_after)},
        )
    except service.UnknownWidget:
        return reply(404, {"error": "Widget not found"})
    except service.InvalidSubmission as e:
        return reply(422, {"error": str(e)})

    if created:
        background.add_task(notify.notify_with_retries, row["id"], widget_id)

    return reply(201, {"id": row["id"]}, background)