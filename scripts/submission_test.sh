#!/usr/bin/env bash
set -a; source .env; set +a
BASE=http://localhost:8000
JSON="Content-Type: application/json"
ORIGIN="Origin: http://localhost:5500"
code() { curl -s -o /dev/null -w "%{http_code}" "$@"; }

TOKEN=$(curl -s -X POST "$SUPABASE_URL/auth/v1/token?grant_type=password" \
  -H "apikey: $SUPABASE_KEY" -H "$JSON" \
  -d '{"email":"freshtest2.user@gmail.com","password":"password123"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
AUTH="Authorization: Bearer $TOKEN"

WID=$(curl -s -X POST $BASE/widgets -H "$AUTH" -H "$JSON" \
  -d '{"type":"contact_form","title":"Submission test","fields":[{"name":"email","label":"Email","type":"email","required":true},{"name":"message","label":"Message","type":"textarea"}]}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")
echo "widget: $WID"

echo; echo "== 1 preflight (expect 204 and allow headers)"
curl -s -D - -o /dev/null -X OPTIONS $BASE/submissions -H "$ORIGIN" \
  -H "Access-Control-Request-Method: POST" \
  -H "Access-Control-Request-Headers: content-type" \
  | grep -i -E "^HTTP|access-control"

echo; echo "== 2 valid submission (expect 201)"
curl -s -w "  -> %{http_code}\n" -X POST $BASE/submissions -H "$ORIGIN" -H "$JSON" \
  -d "{\"widget_id\":\"$WID\",\"data\":{\"email\":\"visitor@example.com\",\"message\":\"Hello\"}}"

echo "== 3 malformed JSON (expect 400): $(code -X POST $BASE/submissions -H "$JSON" -d '{not json')"

BIG=$(head -c 20000 /dev/zero | tr '\0' 'a')
echo "== 4 oversized (expect 413): $(code -X POST $BASE/submissions -H "$JSON" -d "{\"widget_id\":\"$WID\",\"data\":{\"message\":\"$BIG\"}}")"

echo "== 5 unknown widget (expect 404): $(code -X POST $BASE/submissions -H "$JSON" -d '{"widget_id":"w_nope","data":{"email":"a@b.co"}}')"
echo "== 6 required field missing (expect 422): $(code -X POST $BASE/submissions -H "$JSON" -d "{\"widget_id\":\"$WID\",\"data\":{\"message\":\"hi\"}}")"
echo "== 7 bad email (expect 422): $(code -X POST $BASE/submissions -H "$JSON" -d "{\"widget_id\":\"$WID\",\"data\":{\"email\":\"not-an-email\"}}")"
echo "== 8 unknown field (expect 422): $(code -X POST $BASE/submissions -H "$JSON" -d "{\"widget_id\":\"$WID\",\"data\":{\"email\":\"a@b.co\",\"evil\":\"x\"}}")"
echo "== 9 non-text value (expect 422): $(code -X POST $BASE/submissions -H "$JSON" -d "{\"widget_id\":\"$WID\",\"data\":{\"email\":123}}")"
echo "== 10 extra top-level key (expect 422): $(code -X POST $BASE/submissions -H "$JSON" -d "{\"widget_id\":\"$WID\",\"data\":{\"email\":\"a@b.co\"},\"owner_id\":\"evil\"}")"

echo; echo "== 11 error responses carry CORS header (expect the header)"
curl -s -D - -o /dev/null -X POST $BASE/submissions -H "$JSON" -d '{not json' | grep -i "access-control-allow-origin"

echo; echo "== 12 rows stored for this widget (expect 1)"
docker compose exec -T db psql -U postgres -d widgets -tAc "SELECT count(*) FROM submissions WHERE widget_id='$WID'"

curl -s -o /dev/null -X DELETE $BASE/widgets/$WID -H "$AUTH"