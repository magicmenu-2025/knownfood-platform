#!/usr/bin/env bash
set -uo pipefail
work=$(mktemp -d "${TMPDIR:-/tmp}/librekitchen-verify.XXXXXX")
trap 'rm -rf "$work"' EXIT
fail=0
resolve=()
if [[ -n "${LIBREKITCHEN_APEX_IP:-}" ]]; then resolve=(--resolve "librekitchen.org:443:$LIBREKITCHEN_APEX_IP"); fi
get() {
  local name=$1 url=$2
  local -a origin=()
  if [[ "$name" == manifest || "$name" == dag_schema ]]; then origin=(-H "Origin: https://librekitchen.org"); fi
  local code
  if code=$(curl --silent --show-error --fail --max-time 30 ${resolve[@]+"${resolve[@]}"} ${origin[@]+"${origin[@]}"} --dump-header "$work/$name.headers" --output "$work/$name.body" --write-out "%{http_code}" "$url") && [[ "$code" == 200 ]]; then
    printf 'PASS HTTPS %s\n' "$url"
  else
    printf 'FAIL HTTPS %s\n' "$url"
    fail=1
  fi
}
get home https://librekitchen.org/
get web_health https://librekitchen.org/api/health
get api_health https://api.librekitchen.org/healthz
get dags https://api.librekitchen.org/v1/dags
get diets https://api.librekitchen.org/v1/diets
get manifest https://spec.librekitchen.org/manifest.json
get dag_schema https://spec.librekitchen.org/spec/dag/v1/1.0.0/schema.json
if redirect=$(curl --silent --show-error --max-time 30 --output /dev/null --write-out '%{http_code} %{redirect_url}' https://www.librekitchen.org/); then
  if [[ "$redirect" == '301 https://librekitchen.org/' ]]; then printf 'PASS www redirect\n'; else printf 'FAIL www redirect: %s\n' "$redirect"; fail=1; fi
else printf 'FAIL www redirect\n'; fail=1; fi
if python3 - "$work" <<'PY'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1])
try:
    dags = json.loads((p / 'dags.body').read_text())
    diets = json.loads((p / 'diets.body').read_text())
    manifest = json.loads((p / 'manifest.body').read_text())
    schema = json.loads((p / 'dag_schema.body').read_text())
    assert dags.get('items'), 'no seeded DAGs'
    slugs = [d.get('slug', '') for d in diets]
    assert any(s.startswith('fimc-') for s in slugs), 'no FIMC protocol'
    assert any(s.startswith('flourishing-') for s in slugs), 'no Flourishing protocol'
    assert len(manifest.get('schemas', {})) == 7, 'manifest does not contain seven schemas'
    assert schema.get('$schema') == 'https://json-schema.org/draft/2020-12/schema', 'unexpected schema draft'
    for name in ('manifest', 'dag_schema'):
        headers = (p / (name + '.headers')).read_text().lower()
        assert 'access-control-allow-origin: *' in headers, f'{name} missing CORS'
    assert 'immutable' in (p / 'dag_schema.headers').read_text().lower(), 'schema missing immutable cache policy'
except (OSError, ValueError, AssertionError) as e:
    print(f'FAIL content: {e}')
    sys.exit(1)
print('PASS seeded catalogs and schema content/headers')
PY
then :; else fail=1; fi
expected='"v=DMARC1; p=quarantine; adkim=r; aspf=r; rua=mailto:dmarc_rua@onsecureserver.net;"'
if dig +short TXT _dmarc.librekitchen.org | grep -Fqx "$expected"; then printf 'PASS DMARC\n'; else printf 'FAIL DMARC\n'; fail=1; fi
if [[ -n "${LIBREKITCHEN_VERIFY_API_KEY:-}" && -n "${LIBREKITCHEN_VERIFY_TWIN_ID:-}" ]]; then
  if node - "$PWD/apps/commons-web/node_modules/ws" <<'JS'
const WebSocket = require(process.argv[2]);
const ws = new WebSocket(`wss://ws.librekitchen.org/?twin_id=${encodeURIComponent(process.env.LIBREKITCHEN_VERIFY_TWIN_ID)}`, {headers: {'X-API-Key': process.env.LIBREKITCHEN_VERIFY_API_KEY}, handshakeTimeout: 15000});
ws.on('open', () => { console.log('PASS authenticated WebSocket'); ws.close(); });
ws.on('error', e => { console.error('FAIL WebSocket:', e.message); process.exitCode = 1; });
JS
  then :; else fail=1; fi
else
  printf 'FAIL authenticated WebSocket: set LIBREKITCHEN_VERIFY_API_KEY and LIBREKITCHEN_VERIFY_TWIN_ID\n'
  fail=1
fi
exit "$fail"
