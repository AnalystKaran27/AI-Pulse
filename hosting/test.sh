#!/usr/bin/env bash
# Tries to get past the front door. Start `npx wrangler dev` first, with SITE_PASSWORD in .dev.vars.
# Usage: test.sh http://127.0.0.1:8787 the-password
set -u
B=$1 PW=$2 bad=0
t() { local want=$1 name=$2; shift 2; local got; got=$(curl -s -o /dev/null -w '%{http_code}' --path-as-is "$@"); [ "$got" = "$want" ] && echo "ok   $name" || { echo "FAIL $name: $got, expected $want"; bad=1; }; }
curl -sI "$B/" | grep -qi "x-robots-tag: noindex" || { echo "FAIL this is not the Groundswell front door"; exit 1; }
for f in / ; do t 401 "stranger sees only the password page" "$B$f"; done
for f in /app.js /index.html /stories.js /icon.svg /plates/policy.webp /data/live.json /%61pp.js //app.js /enter/../app.js /worker.js /.dev.vars "/app.js?x=/enter"; do t 401 "stranger blocked from $f" "$B$f"; done
t 401 "stranger blocked by HEAD" -I "$B/app.js"
t 401 "wrong password" -d password=nope "$B/enter"
t 401 "empty password" -d x=1 "$B/enter"
t 401 "invented pass" -H "Cookie: __Host-groundswell=9999999999999.$(printf 'a%.0s' $(seq 64))" "$B/app.js"
t 403 "stranger cannot deliver news" -X PUT -d '{"wire":[1]}' "$B/data/live.json"
t 403 "wrong key cannot deliver news" -X PUT -H "Authorization: Bearer x" -d '{"wire":[1]}' "$B/data/live.json"
t 403 "stranger cannot use the reader" -X POST -d '{"messages":[]}' "$B/think"
t 403 "wrong key cannot use the reader" -X POST -H "Authorization: Bearer x" -d '{"messages":[]}' "$B/think"
t 401 "password itself is not a key" -H "Authorization: Bearer $PW" "$B/data/live.json"
K=$(printf collector | openssl dgst -sha256 -hmac "$PW" | sed 's/.* //')
t 401 "collector key opens nothing else" -H "Authorization: Bearer $K" "$B/app.js"
t 400 "broken edition refused" -X PUT -H "Authorization: Bearer $K" -d 'nonsense' "$B/data/live.json"
t 400 "reader refuses unknown models" -X POST -H "Authorization: Bearer $K" -d '{"model":"x","messages":[]}' "$B/think"
t 403 "reader answers questions only" -H "Authorization: Bearer $K" "$B/think"
C=$(curl -s -D - -o /dev/null -d "password=$PW" "$B/enter" | tr -d '\r' | sed -n 's/^set-cookie: \([^;]*\).*/\1/Ip')
for f in / /app.js /engrave.js /fonts/jost-latin-wght-normal.woff2 /plates/policy.webp; do t 200 "signed in gets $f" -H "Cookie: $C" "$B$f"; done
t 401 "altered pass" -H "Cookie: ${C/=1/=2}" "$B/app.js"
t 403 "a visitor cannot deliver news" -X PUT -H "Cookie: $C" -d '{"wire":[1]}' "$B/data/live.json"
t 403 "a visitor cannot use the reader" -X POST -H "Cookie: $C" -d '{"messages":[]}' "$B/think"
t 401 "stranger cannot read the sources" "$B/feed?n=0"
t 401 "stranger cannot ask for briefs" -X POST -d '[]' "$B/brief"
t 401 "stranger cannot see stored briefs" "$B/data/briefs.json"
t 200 "signed in gets the source list" -H "Cookie: $C" "$B/feed"
t 404 "only listed sources" -H "Cookie: $C" "$B/feed?n=https://example.com"
t 404 "no source beyond the list" -H "Cookie: $C" "$B/feed?n=999"
t 403 "briefs only from this site" -X POST -H "Cookie: $C" -H "Origin: https://example.com" -d '[]' "$B/brief"
t 400 "briefs only for headlines" -X POST -H "Cookie: $C" -H "Origin: $B" -d '[{"h":"x","o":"BBC News","u":"https://example.com/","a":""}]' "$B/brief"
t 405 "collector key replaces only the edition" -X PUT -H "Authorization: Bearer $K" -d '{"wire":[1]}' "$B/data/briefs.json"
exit $bad
