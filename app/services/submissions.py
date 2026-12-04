import re

from app.repositories import submissions as repo
from app.repositories import widgets as widget_repo
from app import config
from app.services.ratelimit import FixedWindowLimiter
from app.services import geo

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAX_VALUE_LEN = 2000
ip_limiter = FixedWindowLimiter(config.RATE_LIMIT_IP, config.RATE_WINDOW_SECONDS)
widget_limiter = FixedWindowLimiter(config.RATE_LIMIT_WIDGET, config.RATE_WINDOW_SECONDS)

HONEYPOT_FIELD = "website"


class RateLimited(Exception):
    def __init__(self, retry_after):
        self.retry_after = retry_after


def is_honeypot_hit(data):
    return bool(data.get(HONEYPOT_FIELD, "").strip())


def check_rate_limits(ip, widget_id):
    ok, retry = ip_limiter.allow(f"ip:{ip}")
    if not ok:
        raise RateLimited(retry)
    ok, retry = widget_limiter.allow(f"widget:{widget_id}")
    if not ok:
        raise RateLimited(retry)

class UnknownWidget(Exception):
    pass


class InvalidSubmission(Exception):
    pass


def clean_data(fields, data):
    allowed = {f["name"]: f for f in fields}

    for key in data:
        if key not in allowed:
            raise InvalidSubmission(f"Unknown field: {key[:50]}")

    cleaned = {}
    for name, field in allowed.items():
        value = data.get(name, "").strip()
        if field.get("required") and not value:
            raise InvalidSubmission(f"Field '{name}' is required")
        if len(value) > MAX_VALUE_LEN:
            raise InvalidSubmission(f"Field '{name}' is too long")
        if value and field.get("type") == "email" and not EMAIL_RE.match(value):
            raise InvalidSubmission(f"Field '{name}' must be a valid email")
        if value:
            cleaned[name] = value
    return cleaned


def submit(widget_id, data, ip, idempotency_key=None):
    check_rate_limits(ip, widget_id)
    widget = widget_repo.get_for_submission(widget_id)
    if widget is None:
        raise UnknownWidget()
    cleaned = clean_data(widget["fields"], data)
    enriched = geo.enrich(ip)
    row, created = repo.create(
        widget["id"], widget["owner_id"], cleaned, ip, enriched, idempotency_key
    )
    return row, created, widget["id"]