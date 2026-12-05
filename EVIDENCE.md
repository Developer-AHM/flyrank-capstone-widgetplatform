## Requirement: Real persistence, schema as migrations, right indexes

Command: `alembic upgrade head`
Output: `Running upgrade -> 4efe1cb404f8, create widgets and submissions`

Command: `\di` in psql
Output: ix_widgets_owner, ix_submissions_widget_created, ix_submissions_owner_created, ux_submissions_idempotency present.

Command: `alembic downgrade base && alembic upgrade head`
Output: both ran cleanly (schema removed and rebuilt).

## Requirement: Multi-tenant isolation (data layer)

Command: Python script creating a widget as owner A, then reading/listing/deleting as owner B.
Output:
A can get it: True
B can get it: False
A list size: 1 / B list size: 0
B can delete it: False
owner_id in body rejected: ValidationError

## Requirement: Multi-tenant isolation + authenticated widget CRUD

Command: `bash scripts/isolation_test.sh`
Output:
token lengths A/B: 944 947
1 no token (401): 401
2 owner reads (200): 200
3 other tenant reads (404): 404
4 B lists (200): 200   body: []
5 B updates A's (404): 404
6 B deletes A's (404): 404
7 smuggled owner_id (422): 422
8 A deletes own (204): 204

## Requirement: Fast, cached widget delivery

Command: `bash scripts/delivery_test.sh` (3 consecutive runs, all passing)
Output (one run):
config headers: 200, cache-control: public, max-age=60, etag: "w_..-v1", access-control-allow-origin: *
config body: no owner_id
same ETag -> 304
after PUT edit, old ETag -> 200
unknown widget -> 404
bundle: 200, application/javascript, cache-control: public, max-age=31536000, immutable
snippet (owner): <script src="http://localhost:8000/widget.v1.js?id=w_..."></script>
snippet without token -> 401

## Requirement: Cross-origin submissions work (CORS + preflight) and widget renders on a second origin

Setup: widget page served from http://localhost:5500, API on http://localhost:8000.
Proof: docs/evidence/probe1-browser-cors.png. Network tab shows OPTIONS /submissions -> 204 (preflight), then POST /submissions -> 201.
DB row: docker compose exec -T db psql -U postgres -d widgets -c "SELECT id, widget_id, data, ip FROM submissions WHERE data->>'email' IS NOT NULL ORDER BY id LIMIT 1"

## Requirement: Malformed and oversized payloads -> clean 4xx, never 500

Command: `bash scripts/submission_test.sh`
Output: preflight 204 with allow headers; valid 201; malformed JSON 400; oversized 413; unknown widget 404; 5 invalid-data cases 422; CORS header present on error responses; exactly 1 row stored.

## Requirement: Rate limiting (Probe 3) and honeypot (Probe 6)

Command: `bash scripts/abuse_test.sh`
Output:
honeypot: status 201, rows stored 0
burst: 201 x10 then 429 x5
429 response: retry-after: 60, access-control-allow-origin: *, {"error":"Too many requests, slow down"}
health/config during flood: 200
stored rows: 10
After waiting 61 seconds (rerun of the same script): the first 10 submissions returned 201 again, then 429 x5. The limit window reset, so normal traffic is served after a burst.

## Requirement: Geo fallback chain (Probe 4)

Command: `bash scripts/geo_test.sh` (GEO_MODE=mock)
Output:
1 both up: 23|Pakistan|Lahore|a
2 A down, B up: 24|Pakistan|Karachi|b
3 both down: status 201, 25|||none (stored without geo)

## Requirement: Safe side effect (Probe 5) and idempotency

Command: `bash scripts/sideeffects_test.sh`
Output:
1 notify forced to fail: {"id":26} -> 201, rows 1
  uvicorn log: (WARNING: notify attempt 1/3 failed for submission 26: mail server unreachable (forced)
  WARNING: notify attempt 2/3 failed for submission 26: mail server unreachable (forced)
  WARNING: notify attempt 3/3 failed for submission 26: mail server unreachable (forced)
  ERROR: ALERT: notification permanently failed for submission 26
2 same Idempotency-Key twice: id 27 and id 27, rows 2 total
3 different key: rows 3 total

## Requirement: Dashboard API (Probe 1, visible via dashboard) with tenant isolation

Command: `bash scripts/dashboard_test.sh`
Output:
1 no token: 401
2 A lists filtered: total 3, items 2, limit 2
3 A stats: per_widget [('Dash test', 3)], countries Pakistan 3 / Unknown 1
4 B asks for A's widget: total 0, items 0
5 limit=100000: 422
6 page: 200
Screenshot: docs/evidence/dashboard.png