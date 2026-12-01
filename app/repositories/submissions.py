from psycopg.types.json import Jsonb

from app import db


def create(widget_id, owner_id, data, ip, geo=None):
    geo = geo or {}
    with db.connect() as conn:
        return conn.execute(
            """INSERT INTO submissions
               (widget_id, owner_id, data, ip, country, city, geo_provider)
               VALUES (%s, %s, %s, %s, %s, %s, %s)
               RETURNING id, created_at""",
            (widget_id, owner_id, Jsonb(data), ip,
             geo.get("country"), geo.get("city"), geo.get("geo_provider")),
        ).fetchone()