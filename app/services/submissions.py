import re

from app.repositories import submissions as repo
from app.repositories import widgets as widget_repo

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAX_VALUE_LEN = 2000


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


def submit(widget_id, data, ip):
    widget = widget_repo.get_for_submission(widget_id)
    if widget is None:
        raise UnknownWidget()
    cleaned = clean_data(widget["fields"], data)
    return repo.create(widget["id"], widget["owner_id"], cleaned, ip)