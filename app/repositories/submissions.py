from psycopg.types.json import Jsonb

from app import db


def create(widget_id, owner_id, data, ip, geo=None, idempotency_key=None):
    geo = geo or {}
    with db.connect() as conn:
        row = conn.execute(
            """INSERT INTO submissions
               (widget_id, owner_id, data, ip, country, city, geo_provider, idempotency_key)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (widget_id, idempotency_key) DO NOTHING
               RETURNING id, created_at""",
            (widget_id, owner_id, Jsonb(data), ip,
             geo.get("country"), geo.get("city"), geo.get("geo_provider"), idempotency_key),
        ).fetchone()
        if row is not None:
            return row, True
        existing = conn.execute(
            "SELECT id, created_at FROM submissions WHERE widget_id = %s AND idempotency_key = %s",
            (widget_id, idempotency_key),
        ).fetchone()
        return existing, False