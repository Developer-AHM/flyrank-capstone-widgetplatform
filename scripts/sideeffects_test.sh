#!/usr/bin/env bash
set -a; source .env; set +a
BASE=http://localhost:8000
JSON="Content-Type: application/json"

TOKEN=$(curl -s -X POST "$SUPABASE_URL/auth/v1/token?grant_type=password" \
  -H "apikey: $SUPABASE_KEY" -H "$JSON" \
  -d '{"email":"freshtest2.user@gmail.com","password":"password123"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
[ -z "$TOKEN" ] && { echo "ERROR: could not get a token from Supabase"; exit 1; }
AUTH="Authorization: Bearer $TOKEN"
WID=$(curl -s -X POST $BASE/widgets -H "$AUTH" -H "$JSON" \
  -d '{"type":"contact_form","title":"Side effects","fields":[{"name":"email","label":"Email","type":"email","required":true}]}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")
[ -z "$WID" ] && { echo "ERROR: could not create a widget"; exit 1; }
BODY="{\"widget_id\":\"$WID\",\"data\":{\"email\":\"a@b.co\"}}"
count() { docker compose exec -T db psql -U postgres -d widgets -tAc "SELECT count(*) FROM submissions WHERE widget_id='$WID'"; }
setn() { curl -s -o /dev/null -X POST $BASE/_test/notify/$1; }

echo "== 1 notify forced to FAIL (expect 201 and stored)"
setn fail
echo "response: $(curl -s -w ' -> %{http_code}' -X POST $BASE/submissions -H "$JSON" -d "$BODY")"
echo "rows (expect 1): $(count)"
sleep 4
echo "(check the uvicorn tab for 3 failed attempts and an ALERT line)"
setn ok

echo; echo "== 2 idempotency: same key twice (expect same id, 1 extra row)"
K="Idempotency-Key: retry-$RANDOM"
echo "first : $(curl -s -X POST $BASE/submissions -H "$JSON" -H "$K" -d "$BODY")"
echo "second: $(curl -s -X POST $BASE/submissions -H "$JSON" -H "$K" -d "$BODY")"
echo "rows (expect 2 total): $(count)"

echo; echo "== 3 different key creates a new row (expect 3 total)"
curl -s -o /dev/null -X POST $BASE/submissions -H "$JSON" -H "Idempotency-Key: other-$RANDOM" -d "$BODY"
echo "rows: $(count)"

curl -s -o /dev/null -X DELETE $BASE/widgets/$WID -H "$AUTH"