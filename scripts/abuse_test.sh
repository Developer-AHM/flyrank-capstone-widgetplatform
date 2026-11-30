#!/usr/bin/env bash
set -a; source .env; set +a
BASE=http://localhost:8000
JSON="Content-Type: application/json"
code() { curl -s -o /dev/null -w "%{http_code}" "$@"; }

TOKEN=$(curl -s -X POST "$SUPABASE_URL/auth/v1/token?grant_type=password" \
  -H "apikey: $SUPABASE_KEY" -H "$JSON" \
  -d '{"email":"freshtest2.user@gmail.com","password":"password123"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
AUTH="Authorization: Bearer $TOKEN"

WID=$(curl -s -X POST $BASE/widgets -H "$AUTH" -H "$JSON" \
  -d '{"type":"contact_form","title":"Abuse test","fields":[{"name":"email","label":"Email","type":"email","required":true}]}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")
echo "widget: $WID"
BODY="{\"widget_id\":\"$WID\",\"data\":{\"email\":\"a@b.co\"}}"

echo; echo "== honeypot: filled hidden field (expect 201, nothing stored)"
echo "status: $(code -X POST $BASE/submissions -H "$JSON" -d "{\"widget_id\":\"$WID\",\"data\":{\"email\":\"a@b.co\",\"website\":\"http://spam.example\"}}")"
echo "rows after honeypot (expect 0): $(docker compose exec -T db psql -U postgres -d widgets -tAc "SELECT count(*) FROM submissions WHERE widget_id='$WID'")"

echo; echo "== burst: 15 rapid submissions"
for i in $(seq 1 15); do printf "%s " "$(code -X POST $BASE/submissions -H "$JSON" -d "$BODY")"; done; echo
echo "(expect first ${RATE_LIMIT_IP:-10} to be 201, rest 429)"

echo; echo "== 429 response details"
curl -s -D - -X POST $BASE/submissions -H "$JSON" -d "$BODY" | grep -i -E "^HTTP|retry-after|access-control|error"

echo; echo "== service still up for other endpoints (expect 200)"
echo "health: $(code $BASE/health)"
echo "config: $(code $BASE/widgets/$WID/config)"

echo; echo "== stored rows (expect equal to the number of 201s)"
docker compose exec -T db psql -U postgres -d widgets -tAc "SELECT count(*) FROM submissions WHERE widget_id='$WID'"

curl -s -o /dev/null -X DELETE $BASE/widgets/$WID -H "$AUTH"