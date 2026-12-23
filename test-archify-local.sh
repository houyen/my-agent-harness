#!/usr/bin/env bash
# Test skills/archify-local: từ chối đúng khi thiếu/sai bản cài, và (nếu máy đã setup) render thật không mở trình duyệt.
set -uo pipefail
cd "$(dirname "$0")"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/archify-test.XXXXXX")"; trap 'rm -rf "$TMP"' EXIT
PASS=0; FAIL=0
ok(){ if eval "$2"; then PASS=$((PASS+1)); echo "  ok  $1"; else FAIL=$((FAIL+1)); echo "  NO  $1"; fi; }
al(){ python3 -I skills/archify-local/scripts/archify_local.py "$@" 2>&1; }
empty(){ ARCHIFY_LOCAL_HOME="$TMP/none" al "$@"; }
COMMIT="$(sed -n 's/^COMMIT = "\([0-9a-f]*\)".*/\1/p' skills/archify-local/scripts/archify_local.py)"
cat > "$TMP/good.json" <<'J'
{"schema_version":3,"diagram_type":"lifecycle","meta":{"title":"Job","locale":"en","output":"job.html","quality_profile":"showcase"},
"mainPath":["queued","running","done"],
"states":[{"id":"queued","type":"start","label":"queued"},{"id":"running","type":"active","label":"running"},{"id":"done","type":"success","label":"done"},{"id":"failed","type":"failure","label":"failed"}],
"transitions":[{"id":"a","from":"queued","to":"running","label":"start"},{"id":"b","from":"running","to":"done","label":"finish"},{"id":"c","from":"running","to":"failed","label":"error"}]}
J
sed 's#"Job"#"/Users/example/private"#' "$TMP/good.json" > "$TMP/leak.json"
sed 's#"to":"done"#"to":"nowhere"#' "$TMP/good.json" > "$TMP/broken.json"

o="$(empty status)"; rc=$?
ok "chưa cài: status rc 1, chỉ cách setup" '[ "$rc" = 1 ] && [[ "$o" == *"setup"* ]]'
o="$(empty render lifecycle "$TMP/leak.json" "$TMP/x.html")"; rc=$?
ok "JSON chứa đường dẫn home: từ chối" '[ "$rc" = 1 ] && [[ "$o" == *"home directory path"* ]]'
o="$(empty render lifecycle "$TMP/good.json" "$TMP/x.txt")"; rc=$?
ok "đầu ra không phải .html: từ chối" '[ "$rc" = 1 ]'
mkdir -p "$TMP/wrong/$COMMIT" && git -C "$TMP/wrong/$COMMIT" init -q && git -C "$TMP/wrong/$COMMIT" -c user.name=t -c user.email=t@example.invalid commit -q --allow-empty -m x
o="$(ARCHIFY_LOCAL_HOME="$TMP/wrong" al status)"; rc=$?
ok "bản cài sai commit: từ chối" '[ "$rc" = 1 ] && [[ "$o" == *"expected $COMMIT"* ]]'

if al status >/dev/null; then
  mkdir "$TMP/out"
  o="$(al render lifecycle "$TMP/good.json" "$TMP/out/job.html")"; rc=$?
  ok "render thật: rc 0" '[ "$rc" = 0 ] && [[ "$o" == *"ok: "* ]]'
  ok "chỉ để lại file HTML, không có đường dẫn máy" '[ "$(ls -A "$TMP/out")" = job.html ] && ! grep -qF "$TMP" "$TMP/out/job.html"'
  o="$(al render lifecycle "$TMP/broken.json" "$TMP/out/bad.html")"; rc=$?
  ok "sơ đồ sai: rc 1, không ghi HTML" '[ "$rc" = 1 ] && [ ! -e "$TMP/out/bad.html" ]'
  o="$(al analyze "$PWD" --out "$PWD/out/x")"; rc=$?
  ok "analyze ghi vào trong repo: từ chối" '[ "$rc" = 1 ] && [[ "$o" == *"outside"* ]]'
  o="$(python3 -I - "$TMP/out/job.html" <<'PY'
import importlib.util, sys
sys.dont_write_bytecode = True
s = importlib.util.spec_from_file_location("al", "skills/archify-local/scripts/archify_local.py")
m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
r = m.archify("browser-check", sys.argv[1], "--json")
print(r.returncode, r.stdout, r.stderr)
PY
)"
  ok "browser-check qua wrapper không khởi động được trình duyệt" '[[ "$o" != 0* ]] && [[ "$o" == *"ARCHIFY_CHROME"* ]]'
else
  echo "  BỎ QUA: chưa setup Archify trên máy này, không kiểm phần render"
fi
echo; printf 'TỔNG: %d PASS · %d FAIL\n' "$PASS" "$FAIL"
[ "$FAIL" = 0 ]
