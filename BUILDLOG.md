# BUILDLOG

AI assistant used: Claude. Entries are written per stage.

## Stage 0: Design

**Where AI helped**
- Drafted the data model, embed flow, API contracts, layer sketch and resilience rules in `docs/design.md`.
- Explained why choices were made (random widget ids, owner_id on submissions, 404 instead of 403 for other tenants' widgets, plain 201 for honeypot hits).

**What I decided or changed**
- Chose Python + FastAPI, Postgres in Docker, and Supabase for owner auth.
- Rejected the suggested non-goal of "no frontend dashboard". I will build one simple static HTML dashboard page, but only after all core requirements work. The non-goal became: no visual form builder, custom domains, or real CDN/hosting.
- Caught a typo in my local folder name (`platfrom`) and fixed it before the first commit.

**What I need to verify later**
- (write one thing you're unsure about, for example how CORS preflight works or why the geo fallback must be tested with mocks)# BUILDLOG

AI assistant used: Claude. Entries are written per stage.

## Stage 0: Design

**Where AI helped**
- Drafted the data model, embed flow, API contracts, layer sketch and resilience rules in `docs/design.md`.
- Explained why choices were made (random widget ids, owner_id on submissions, 404 instead of 403 for other tenants' widgets, plain 201 for honeypot hits).

**What I decided or changed**
- Chose Python + FastAPI, Postgres in Docker, and Supabase for owner auth.
- Rejected the suggested non-goal of "no frontend dashboard". I will build one simple static HTML dashboard page, but only after all core requirements work. The non-goal became: no visual form builder, custom domains, or real CDN/hosting.
- Caught a typo in my local folder name (`platfrom`) and fixed it before the first commit.

**What I need to verify later**
- (How CORS preflight works or why the geo fallback must be tested with mocks)

## Stage 1: Skeleton

**Where AI helped**
- Drafted the folder layout (routes/services/repositories), config loader, health route, Dockerfile and compose.yaml.
- Explained why the DB address differs between my machine (`localhost:5433`) and inside Docker (`db:5432`).

**What I changed / questioned**
- (one real thing, e.g. asked why the healthcheck replaces `restart: on-failure`)

**What I need to verify later**
- (How the API will connect to Postgres in Stage 2)

## Stage 2: Migrations

**Where AI helped**
- Drafted the Alembic setup, the `env.py` edit, and the migration SQL for `widgets`, `submissions` and four indexes.
- Explained why migrations beat `CREATE TABLE IF NOT EXISTS` (they can change an existing table later).

**What I changed / questioned**
- (one real thing, e.g. why `env.py` reads `.env` instead of `alembic.ini`)

**What I need to verify later**
- Whether the unique idempotency index behaves correctly with NULL keys (Stage 8).

## Stage 3: Auth and widget CRUD

**Where AI helped**
- Drafted the auth guard, widget schemas, repository, service, routes and the isolation script.

**What went wrong / what I learned**
- A stale server gave 404 on /me until it reloaded.
- Long commands pasted into the terminal got garbled and produced misleading 401s, so I moved the test into a script.
- owner_id must come only from the token; extra="forbid" rejects it in the body.

**To verify later**
- Why it gave 404 rather than 403 for another tenant's widget.

## Stage 4: Embed snippet and cached delivery

**Where AI helped**
- Drafted the snippet route, public config with ETag/304, versioned bundle and widget.v1.js.

**What went wrong / what I learned**
- Test script failed with `python: command not found` because the venv was not active in that tab.
- Pasting commands into a tab without `.env` loaded gave empty Supabase URL.
- Two checks failed intermittently (snippet 401, PUT not applied), then passed on three reruns. Added logging to verify_token to see the real cause if it recurs.
- Known limitation: a Supabase outage and a bad token both return 401; 503 would be more accurate.

**To verify later**
- Why the bundle is immutable and must never be edited after release.

## Stage 5: Public submissions and CORS

**Where AI helped**
- Drafted the submission service, route (size cap, manual JSON parse, preflight) and the widget submit code.
- Explained CORS, preflight and why error responses need CORS headers.

**What went wrong / what I learned**
- Bumped the bundle to widget.v2.js instead of editing the immutable v1.
- I missed one edit (the snippet still said v1); grep found it.
- `cd site` failed because the folder didn't exist, so http.server served the whole project folder. I stopped it and now use `cd site && ... --bind 127.0.0.1`.

**To verify later**
- Behind a proxy, request.client.host may not be the visitor's real IP.

## Stage 6: Abuse protection

**Where AI helped**
- Drafted the fixed-window limiter (per IP and per widget), honeypot handling and the attack script.

**What I learned / limitations**
- Limiter is in memory: resets on restart and is not shared across servers. Redis would fix this.
- Fixed windows allow a brief burst across a window boundary.
- Honeypot returns a fake 201 so bots do not adapt.
- request.client.host may be a proxy address in production.

## Stage 7: Geo enrichment

**Where AI helped**
- Drafted the provider interface, fallback chain, mock providers with a switch, and the probe script.

**What I learned / limitations**
- enrich() catches every provider exception, so geo can never break a submission.
- Private IPs are skipped in real mode to save free-tier quota.
- The /_test route only works when GEO_MODE=mock; it should never be enabled in production.
- Mock mode proves the chain deterministically; real APIs were not part of the proof.

## Stage 8: Side effects, retries, idempotency

**Where AI helped**
- Drafted the notifier with retries and an ALERT log, the idempotent insert, and the probe script.

**What went wrong / what I learned**
- I pasted the new submissions `create` into repositories/widgets.py, which broke widget creation (TypeError, 500). The traceback showed the wrong file. Fixed by restoring each function to its own repository.
- I first blamed network/Supabase for the failures; the log proved otherwise. Read the traceback before guessing.
- Limitations: BackgroundTasks jobs are lost if the process crashes (a real queue would fix this); a retried request still consumes rate limit and a geo lookup before the duplicate is detected.

## Stage 9: Dashboard

**Where AI helped**
- Drafted the aggregation SQL, pagination, the service/routes and the static page.

**What I learned**
- First run returned 404 because dashboard was not registered in main.py yet; checking openapi.json showed it.
- The page keeps the token in memory and uses textContent, never innerHTML, so stored submissions cannot run as HTML.
- Limitation: no login UI; the owner pastes a token.