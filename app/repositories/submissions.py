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
    
def list_for_owner(owner_id, widget_id=None, limit=20, offset=0):
    with db.connect() as conn:
        return conn.execute(
            """SELECT id, widget_id, data, ip, country, city, geo_provider, created_at
               FROM submissions
               WHERE owner_id = %s AND (%s::text IS NULL OR widget_id = %s)
               ORDER BY created_at DESC, id DESC
               LIMIT %s OFFSET %s""",
            (owner_id, widget_id, widget_id, limit, offset),
        ).fetchall()


def count_for_owner(owner_id, widget_id=None):
    with db.connect() as conn:
        return conn.execute(
            """SELECT count(*) AS n FROM submissions
               WHERE owner_id = %s AND (%s::text IS NULL OR widget_id = %s)""",
            (owner_id, widget_id, widget_id),
        ).fetchone()["n"]


def stats_for_owner(owner_id):
    with db.connect() as conn:
        per_day = conn.execute(
            """SELECT created_at::date AS day, count(*) AS n
               FROM submissions WHERE owner_id = %s
               GROUP BY day ORDER BY day DESC LIMIT 30""",
            (owner_id,),
        ).fetchall()
        per_widget = conn.execute(
            """SELECT s.widget_id, w.title, count(*) AS n
               FROM submissions s JOIN widgets w ON w.id = s.widget_id
               WHERE s.owner_id = %s
               GROUP BY s.widget_id, w.title ORDER BY n DESC""",
            (owner_id,),
        ).fetchall()
        per_country = conn.execute(
            """SELECT coalesce(country, 'Unknown') AS country, count(*) AS n
               FROM submissions WHERE owner_id = %s
               GROUP BY 1 ORDER BY n DESC""",
            (owner_id,),
        ).fetchall()
    return per_day, per_widget, per_country