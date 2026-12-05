#!/usr/bin/env bash
set -a; source .env; set +a
BASE=http://localhost:8000
JSON="Content-Type: application/json"
tok() { curl -s -X POST "$SUPABASE_URL/auth/v1/token?grant_type=password" -H "apikey: $SUPABASE_KEY" -H "$JSON" \
  -d "{\"email\":\"$1\",\"password\":\"password123\"}" | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])"; }
code() { curl -s -o /dev/null -w "%{http_code}" "$@"; }

TA=$(tok freshtest2.user@gmail.com); TB=$(tok tenantb.capstone@gmail.com)
[ -z "$TA" ] || [ -z "$TB" ] && { echo "ERROR: no token"; exit 1; }
A="Authorization: Bearer $TA"; B="Authorization: Bearer $TB"

WID=$(curl -s -X POST $BASE/widgets -H "$A" -H "$JSON" \
  -d '{"type":"contact_form","title":"Dash test","fields":[{"name":"email","label":"Email","type":"email","required":true}]}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")
[ -z "$WID" ] && { echo "ERROR: no widget"; exit 1; }

for i in 1 2 3; do
  curl -s -o /dev/null -X POST $BASE/submissions -H "$JSON" -d "{\"widget_id\":\"$WID\",\"data\":{\"email\":\"v$i@example.com\"}}"
done

echo "1 no token (401): $(code $BASE/dashboard/submissions)"
echo "2 A lists, filtered (expect total 3):"
curl -s "$BASE/dashboard/submissions?widget_id=$WID&limit=2" -H "$A" | python3 -c "import sys,json; d=json.load(sys.stdin); print('  total',d['total'],'items',len(d['items']),'limit',d['limit'])"
echo "3 A stats:"
curl -s $BASE/dashboard/stats -H "$A" | python3 -c "import sys,json; d=json.load(sys.stdin); print('  total',d['total'],'| per_widget',[(x['title'],x['count']) for x in d['per_widget'] if x['widget_id']=='$WID'],'| countries',d['per_country'][:3])"
echo "4 B asks for A's widget (expect total 0):"
curl -s "$BASE/dashboard/submissions?widget_id=$WID" -H "$B" | python3 -c "import sys,json; d=json.load(sys.stdin); print('  total',d['total'],'items',len(d['items']))"
echo "5 limit too large (422): $(code "$BASE/dashboard/submissions?limit=100000" -H "$A")"
echo "6 page loads (200): $(code $BASE/dashboard/)"

curl -s -o /dev/null -X DELETE $BASE/widgets/$WID -H "$A"