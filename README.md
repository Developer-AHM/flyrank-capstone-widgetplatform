# Embeddable Widget & Lead-Capture Platform

A backend where a customer defines a widget (signup form, contact form, call to action), pastes one `<script>` line into any website, and safely collects what visitors submit. Submissions are validated, rate limited, spam filtered, enriched with location data, stored, and shown in an owner dashboard.

Capstone project for the FlyRank Backend internship. Stack: Python 3.12, FastAPI, PostgreSQL, Alembic migrations, Supabase Auth, Docker Compose.

## How it works

Three request paths, kept separate:

1. **Owner (authenticated):** creates and manages widgets, gets the embed snippet, reads the dashboard.
2. **Customer website (any origin, public):** loads the cached `widget.v2.js` bundle, which fetches the widget's config and draws the form.
3. **Visitor (public, CORS, protected):** submits the form to `POST /submissions`.

## Architecture

```
 Owner (Supabase JWT)          Customer website (any origin)            Visitor
        |                                   |                              |
        |                       <script src=".../widget.v2.js?id=w_..">    |
        |                                   |                              |
 /widgets (CRUD, snippet)          GET /widgets/{id}/config        POST /submissions
 /dashboard/*                      (public, ETag, max-age=60)      (public, CORS)
        |                                   |                              |
        +-----------------------------------+------------------------------+
                                            |
                 routes/        HTTP only: parse, status codes, CORS headers
                                            |
                 services/      rules: validation, rate limit, honeypot,
                                geo fallback chain, notifications
                                            |
                 repositories/  SQL only (parameterized), tenant filters
                                            |
                                       PostgreSQL
                                (widgets, submissions)
```

Submission pipeline inside `POST /submissions`:

```
size check -> parse JSON -> validate shape -> honeypot -> rate limit (IP, widget)
  -> validate against the widget's fields -> geo lookup (A, then B, else none)
  -> store (idempotent) -> response sent -> background notification (retries, alert)
```

Rule: routes never write SQL, repositories never raise HTTP errors, services never see request objects.

## Run it

Prerequisites: Docker with Compose, and a free [Supabase](https://supabase.com) project. In the Supabase dashboard, go to Authentication, Sign In / Providers, Email, and turn **Confirm email** off for local testing.

```bash
git clone https://github.com/Developer-AHM/flyrank-capstone-widgetplatform.git
cd flyrank-capstone-widgetplatform
cp .env.example .env
```

Edit `.env`: set `SUPABASE_URL` and `SUPABASE_KEY` (the **anon** key from Project Settings, API; never use the `service_role` key), and pick a `POSTGRES_PASSWORD`. Use the same password inside `DATABASE_URL`.

```bash
docker compose up --build
```

This builds the API, starts Postgres, applies the migrations automatically, and serves the API at `http://localhost:8000` (interactive docs at `/docs`). Postgres is published on host port 5433.

### Create an owner and get a token

This API verifies Supabase tokens; Supabase itself handles sign up and login.

```bash
set -a; source .env; set +a

curl -s -X POST "$SUPABASE_URL/auth/v1/signup" \
  -H "apikey: $SUPABASE_KEY" -H "Content-Type: application/json" \
  -d '{"email":"you@gmail.com","password":"choose-a-password"}'

curl -s -X POST "$SUPABASE_URL/auth/v1/token?grant_type=password" \
  -H "apikey: $SUPABASE_KEY" -H "Content-Type: application/json" \
  -d '{"email":"you@gmail.com","password":"choose-a-password"}'
```

Supabase rejects obviously fake domains such as `example.com`. Copy `access_token` from the second response (valid for one hour) and send it as `Authorization: Bearer <token>`. `GET /me` returns your user id.

### Seed demo data

```bash
docker compose exec api python -m scripts.seed <your-user-id>
```

This creates a demo contact form owned by you and prints its embed snippet. Without an argument it seeds for a placeholder owner that no real user can see.

### Try the widget on a second origin

Edit `site/index.html` and put your widget id in the script URL, then:

```bash
cd site && python3 -m http.server 5500 --bind 127.0.0.1
```

Open `http://localhost:5500`. The page is a different origin than the API (port 5500 vs 8000), so a successful submit proves CORS and preflight work.

## API

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/health` | none | liveness |
| GET | `/me` | owner | who am I (helper for finding your user id) |
| POST | `/widgets` | owner | create widget (201) |
| GET | `/widgets` | owner | list my widgets |
| GET | `/widgets/{id}/manage` | owner | get one of my widgets (404 if not mine) |
| PUT | `/widgets/{id}` | owner | replace widget, bumps `version` |
| DELETE | `/widgets/{id}` | owner | delete widget (204) |
| GET | `/widgets/{id}/snippet` | owner | the `<script>` line to paste |
| GET | `/widgets/{id}/config` | public | form config, `ETag`, `Cache-Control: max-age=60`, 304 support |
| GET | `/widget.v2.js` | public | versioned bundle, `max-age=31536000, immutable` |
| OPTIONS | `/submissions` | public | CORS preflight (204) |
| POST | `/submissions` | public | submit a form (201, 400, 404, 413, 422, 429) |
| GET | `/dashboard/submissions` | owner | paginated submissions, `?widget_id=&limit=&offset=` |
| GET | `/dashboard/stats` | owner | totals, per day, per widget, per country |
| GET | `/dashboard/` | public page | simple HTML page; paste a token to load data |
| POST | `/_test/geo/{a\|b}/{up\|down}`, `/_test/notify/{ok\|fail}` | mock mode only | failure switches for the proofs; 404 otherwise |

Errors are always JSON: `{"error": "..."}` for public routes. Bad input returns a 4xx, never a 500.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `POSTGRES_PASSWORD`, `DATABASE_URL` | none | database access |
| `SUPABASE_URL`, `SUPABASE_KEY` | none | verify owner tokens (anon key) |
| `PUBLIC_BASE_URL` | `http://localhost:8000` | base URL in the embed snippet |
| `GEO_MODE` | `mock` in compose | `mock` uses fake providers; `real` calls ip-api.com then ipapi.co |
| `NOTIFY_MODE` | `console` | notifications are logged, not emailed |
| `RATE_LIMIT_IP`, `RATE_LIMIT_WIDGET`, `RATE_WINDOW_SECONDS` | 10, 30, 60 | submission rate limits |

Secrets live only in `.env` (git-ignored). `.env.example` has placeholders.

## Tests

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
```

17 tests run without network, Supabase or a browser: CORS preflight, malformed (400), oversized (413) and wrong-shape (422) payloads, honeypot, geo fallback and degrade, notifier retries and alert, rate limiter recovery, field validation. They need a `.env` file because the app reads its settings at import.

The `scripts/*.sh` files are live end to end probes against the running stack (`isolation`, `delivery`, `submission`, `abuse`, `geo`, `sideeffects`, `dashboard`). They log in as two test users, `freshtest2.user@gmail.com` and `tenantb.capstone@gmail.com` (throwaway accounts), so create those in your Supabase project or edit the emails. The `geo` and `sideeffects` probes need `GEO_MODE=mock`.

## Requirements and evidence

Every requirement has a pasted proof in [EVIDENCE.md](EVIDENCE.md). How each one is met:

| Requirement | How |
|---|---|
| Authenticated CRUD, tenant isolation | Every owner query filters by `owner_id` taken from the verified token; other tenants get 404 |
| Embed snippet, cached delivery, versioned bundle | `/snippet`, config with ETag and 304, `widget.v2.js` immutable |
| Cross-origin submissions, preflight | explicit `OPTIONS` handler, CORS headers on every response including errors |
| Validation, 4xx never 500 | size cap, manual JSON parse, Pydantic shape, per widget field rules |
| Rate limiting, spam control | per IP and per widget limits with 429 and `Retry-After`; hidden honeypot returns a fake 201 and stores nothing |
| Geo fallback chain | provider A, then B, then store without geo |
| Safe side effects, background job, idempotency | notification runs after the response, 3 attempts with backoff, ALERT log; unique `(widget_id, idempotency_key)` index |
| Persistence, migrations, indexes | Alembic migration with four indexes, applied automatically on container start |
| Dashboard | owner only, aggregated in SQL, paginated |

## Limitations

- The rate limiter is in memory. Counts reset on restart and are not shared between servers. Redis would fix this. Fixed windows also allow a short burst across a window boundary.
- Notification jobs run as in-process background tasks. If the process crashes mid retry, the job is lost. A real queue or a jobs table would fix this. Email is simulated by logging.
- A retried request with the same `Idempotency-Key` still uses up a rate limit slot and a geo lookup before the duplicate is detected.
- Behind a proxy, `request.client.host` may be the proxy address rather than the visitor. Forwarded headers are not handled.
- The `/_test/*` routes are disabled outside `GEO_MODE=mock`, but they should be removed from any real deployment.
- Owner login is Supabase's; there is no login UI. The dashboard page needs a pasted token.
- If Supabase is unreachable, owner routes return 401 rather than 503.
- Dashboard text is rendered with `textContent` to avoid XSS; the widget script does the same.
- The probe scripts contain throwaway test account credentials for a practice Supabase project.
- Everything runs locally: no real CDN, domain or hosting.

## Project layout

```
app/
  routes/        HTTP layer
  services/      business logic
  repositories/  SQL
  static/        widget.v2.js, dashboard.html
migrations/      Alembic
scripts/         probe scripts, seed.py
site/            second-origin test page
tests/           pytest suite
docs/            design.md, evidence screenshots
capstone.yaml    evaluator manifest
```