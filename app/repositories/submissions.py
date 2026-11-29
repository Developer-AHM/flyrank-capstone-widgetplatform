from psycopg.types.json import Jsonb

from app import db


def create(widget_id, owner_id, data, ip):
    with db.connect() as conn:
        return conn.execute(
            """INSERT INTO submissions (widget_id, owner_id, data, ip)
               VALUES (%s, %s, %s, %s)
               RETURNING id, created_at""",
            (widget_id, owner_id, Jsonb(data), ip),
        ).fetchone()