# EVIDENCE

One proof per requirement. Commands were run locally against the Docker Postgres database. `GEO_MODE=mock` is used for the geo proof (deterministic).

## 1. Real persistence, schema as migrations, right indexes

Command: `alembic upgrade head`
```
Running upgrade  -> 4efe1cb404f8, create widgets and submissions
```

Command: `\di` in psql. Indexes present: `ix_widgets_owner`, `ix_submissions_widget_created`, `ix_submissions_owner_created`, `ux_submissions_idempotency` (plus primary keys).

Command: `alembic downgrade base && alembic upgrade head`
Output: both ran cleanly (schema removed and rebuilt from one command).

## 2. Authenticated CRUD and multi-tenant isolation

Command: `bash scripts/isolation_test.sh`
```
token lengths A/B: 944 947
1 no token            (401): 401
2 owner reads         (200): 200
3 other tenant reads  (404): 404
4 B lists             (200): 200   body: []
5 B updates A's       (404): 404
6 B deletes A's       (404): 404
7 smuggled owner_id   (422): 422
8 A deletes own       (204): 204
```
Data-layer proof (Python script, owners A and B): `B can get it: False`, `B list size: 0`, `B can delete it: False`, `owner_id in body rejected: ValidationError`.

## 3. Embed snippet and fast, cached widget delivery

Command: `bash scripts/delivery_test.sh`
```
snippet (owner): <script src="http://localhost:8000/widget.v2.js?id=w_f9e15555b4"></script>
snippet without token: 401
config headers: 200, etag: "w_f9e15555b4-v1", cache-control: public, max-age=60, access-control-allow-origin: *
config body: no owner_id
same ETag: 304
after PUT edit, old ETag: 200
unknown widget: 404
bundle (/widget.v2.js): 200, content-type: application/javascript, cache-control: public, max-age=31536000, immutable
```

## 4. Cross-origin submission works (Probe 1)

Setup: customer page served from `http://localhost:5500`, API on `http://localhost:8000`.
Proof: `docs/evidence/probe1-browser-cors.png`. The Network tab shows `OPTIONS /submissions` -> 204 (preflight), then `POST /submissions` -> 201.

Stored row (submission made from the page on port 5500):

Command: `docker compose exec -T db psql -U postgres -d widgets -c "SELECT id, widget_id, data, ip FROM submissions ORDER BY id DESC LIMIT 1"`
```
 id |  widget_id   |                         data                         |    ip
----+--------------+------------------------------------------------------+-----------
 36 | w_d8408ab4f2 | {"email": "visitor@example.com", "message": "hello"} | 127.0.0.1
(1 row)
```

Visible through the dashboard API: see section 10.

## 5. Malformed and oversized payloads give clean 4xx, never 500 (Probe 2)

Command: `bash scripts/submission_test.sh`
```
1 preflight: 204 with allow-origin, allow-methods, allow-headers, max-age
2 valid submission: {"id":1} -> 201
3 malformed JSON: 400
4 oversized: 413
5 unknown widget: 404
6 required field missing: 422
7 bad email: 422
8 unknown field: 422
9 non-text value: 422
10 extra top-level key (owner_id): 422
11 error responses carry access-control-allow-origin: *
12 rows stored: 1 (only the valid one)
```

## 6. Rate limiting (Probe 3) and honeypot (Probe 6)

Command: `bash scripts/abuse_test.sh`
```
honeypot: status 201, rows stored 0
burst of 15: 201 x10, then 429 x5
429 response: retry-after: 60, access-control-allow-origin: *, {"error":"Too many requests, slow down"}
health: 200, config: 200 (service stays up during the flood)
stored rows: 10
```
Recovery: after waiting 61 seconds the same script was run again and the first 10 submissions returned 201 again, then 429 x5. The window reset, so normal traffic is served after a burst. Unit test `test_blocks_after_limit_and_recovers_after_window` proves the same with a fake clock.

## 7. Geo fallback chain (Probe 4)

Command: `bash scripts/geo_test.sh` (GEO_MODE=mock)
```
1 both up:        23|Pakistan|Lahore|a
2 A down, B up:   24|Pakistan|Karachi|b
3 both down:      status 201, 25|||none   (stored without geo)
```

## 8. Safe side effect (Probe 5), idempotency, background job with retries

Command: `bash scripts/sideeffects_test.sh`
```
1 notify forced to fail: {"id":26} -> 201, rows 1
2 same Idempotency-Key twice: id 27 and id 27, rows 2 total
3 different key: rows 3 total
```

API log during check 1 (retries with backoff, run as a background task):
```
WARNING:  notify attempt 1/3 failed for submission 26: mail server unreachable (forced)
WARNING:  notify attempt 2/3 failed for submission 26: mail server unreachable (forced)
WARNING:  notify attempt 3/3 failed for submission 26: mail server unreachable (forced)
```

Failure alert (captured from the automated test, which forces the same failure):

Command: `python -m pytest tests/test_notify.py -q -s -o log_cli=true -o log_cli_level=INFO`
```
WARNING  uvicorn.error:notify.py:30 notify attempt 1/3 failed for submission 26: mail server unreachable (forced)
WARNING  uvicorn.error:notify.py:30 notify attempt 2/3 failed for submission 26: mail server unreachable (forced)
WARNING  uvicorn.error:notify.py:30 notify attempt 3/3 failed for submission 26: mail server unreachable (forced)
ERROR    uvicorn.error:notify.py:34 ALERT: notification permanently failed for submission 26
PASSED
1 passed in 0.03s
```
The test also asserts the backoff schedule (1s then 2s) and that the function never raises.

## 9. Automated tests

Command: `python -m pytest -q`
```
17 passed, 1 warning in 1.67s
```
Covers: CORS preflight, malformed JSON (400), oversized (413), wrong shape (422), honeypot fake success, geo fallback and all-down degrade, private IPs skipped, notifier retry schedule and ALERT, rate limiter recovery, field validation.

## 10. Dashboard API with tenant isolation

Command: `bash scripts/dashboard_test.sh`
```
1 no token: 401
2 A lists filtered: total 3, items 2, limit 2
3 A stats: per_widget [('Dash test', 3)], countries Pakistan 3 / Unknown 1
4 B asks for A's widget: total 0, items 0
5 limit=100000: 422
6 page: 200
```
Screenshot: `docs/evidence/dashboard.png`.

## 11. Layered architecture

Command: `find app -type f -not -path "*/__pycache__/*" | sort`
```
app/config.py
app/db.py
app/__init__.py
app/main.py
app/repositories/__init__.py
app/repositories/submissions.py
app/repositories/widgets.py
app/routes/dashboard.py
app/routes/delivery.py
app/routes/deps.py
app/routes/health.py
app/routes/__init__.py
app/routes/me.py
app/routes/submissions.py
app/routes/testhooks.py
app/routes/widgets.py
app/schemas.py
app/services/auth.py
app/services/dashboard.py
app/services/geo.py
app/services/__init__.py
app/services/notify.py
app/services/ratelimit.py
app/services/submissions.py
app/services/widgets.py
app/static/dashboard.html
app/static/widget.v2.js
```

Rules: routes handle HTTP only, services hold logic, repositories are the only code that touches Postgres.

Check: SQL keywords outside `app/repositories/`, and `HTTPException` or `fastapi` imports in services and repositories:
```
No matches
```

## 12. Secrets clean

Commands:
```
git log --all --full-history -- .env
git ls-files | grep -E "^\.env$"
git grep -n -i -E "eyJ|service_role|supabase\.co" -- . ':!EVIDENCE.md' ':!README.md' ':!capstone.yaml' ':!docs' | head
```
Output: all three print nothing. `.env` was never committed, is not tracked, and no token, service key or Supabase URL appears in committed code. `.env` is in `.gitignore`; `.env.example` contains placeholders only.

## 13. Clean-clone run

## 13. Clean-clone run

Steps (following README.md literally, in /tmp, outside the project):
```
git clone https://github.com/Developer-AHM/flyrank-capstone-widgetplatform.git
cd flyrank-capstone-widgetplatform
cp .env.example .env        # then filled in SUPABASE_URL, SUPABASE_KEY, POSTGRES_PASSWORD, DATABASE_URL
docker compose up --build
```

Run on an empty database volume (`Volume ..._pgdata Created`). API log:
```
api-1  | Running upgrade  -> 4efe1cb404f8, create widgets and submissions
api-1  | Uvicorn running on http://0.0.0.0:8000
```

Checks from a second terminal:
```
curl -i http://localhost:8000/health                       -> 200 OK {"status":"ok"}
curl -s -X POST http://localhost:8000/_test/notify/ok      -> {"fail":false}   (mock mode active in the container)
docker compose exec api python -m scripts.seed             -> seeded widget: w_8927ddff38
(paste the /me result here)
```

Timing: 10:31:40 to 10:31:54, about 14 seconds. This used Docker's layer cache on my machine. The first cold build on this machine took about 250 seconds (image download plus pip install), so a first run on a new machine should take a few minutes plus Docker and Supabase setup.

Note: an earlier clone run reused my existing database volume (same folder name, so same Compose project name), so no migration ran; it was repeated after `docker compose down -v` to prove the empty-database case above.