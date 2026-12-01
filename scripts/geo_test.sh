#!/usr/bin/env bash
set -a; source .env; set +a
BASE=http://localhost:8000
JSON="Content-Type: application/json"

TOKEN=$(curl -s -X POST "$SUPABASE_URL/auth/v1/token?grant_type=password" \
  -H "apikey: $SUPABASE_KEY" -H "$JSON" \
  -d '{"email":"freshtest2.user@gmail.com","password":"password123"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
AUTH="Authorization: Bearer $TOKEN"
WID=$(curl -s -X POST $BASE/widgets -H "$AUTH" -H "$JSON" \
  -d '{"type":"contact_form","title":"Geo test","fields":[{"name":"email","label":"Email","type":"email","required":true}]}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")
BODY="{\"widget_id\":\"$WID\",\"data\":{\"email\":\"a@b.co\"}}"
row() { docker compose exec -T db psql -U postgres -d widgets -tAc "SELECT id, country, city, coalesce(geo_provider,'none') FROM submissions WHERE widget_id='$WID' ORDER BY id DESC LIMIT 1"; }
set_geo() { curl -s -o /dev/null -X POST $BASE/_test/geo/$1/$2; }

echo "== 1 both up (expect provider a)"
set_geo a up; set_geo b up
curl -s -o /dev/null -X POST $BASE/submissions -H "$JSON" -d "$BODY"; row

echo "== 2 A down, B up (expect provider b)"
set_geo a down
curl -s -o /dev/null -X POST $BASE/submissions -H "$JSON" -d "$BODY"; row

echo "== 3 both down (expect stored, provider none, empty geo)"
set_geo b down
echo "status: $(curl -s -o /dev/null -w '%{http_code}' -X POST $BASE/submissions -H "$JSON" -d "$BODY")"
row

set_geo a up; set_geo b up
curl -s -o /dev/null -X DELETE $BASE/widgets/$WID -H "$AUTH"