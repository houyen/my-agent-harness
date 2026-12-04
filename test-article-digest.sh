#!/usr/bin/env bash
# Test skills/article-digest/scripts/check_digest.py: trích dẫn đúng/sai, số liệu đúng/sai, dấu ..., định dạng số, lỗi đầu vào.
set -uo pipefail
cd "$(dirname "$0")"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/digest-test.XXXXXX")"; trap 'rm -rf "$TMP"' EXIT
PASS=0; FAIL=0
ok(){ if eval "$2"; then PASS=$((PASS+1)); echo "  ok  $1"; else FAIL=$((FAIL+1)); echo "  NO  $1"; fi; }
S=skills/article-digest/scripts/check_digest.py
cat > "$TMP/a.md" <<'M'
# Skills over MCP
A skill on disk is a copy. The list carries `"ttlMs": 3600000` and the size is 1795 bytes.
Enes said: "Skills have a versioning problem. Everyone has their own copy on disk, and some are stale."
Version is at [0.4.15](https://example.com/x) today. Share is 42%.
M
cat > "$TMP/good.md" <<'M'
- Trích: "Skills have a versioning problem. Everyone has their own copy on disk, and some are stale."
- Rút gọn: "Skills have a versioning problem... some are stale."
- Số: 1.795 byte, 3600000, 0.4.15, 42%.
M
cat > "$TMP/bad.md" <<'M'
- Trích: "Skills have no versioning problem at all, every copy is fresh."
- Số: 9999 byte.
M
python3 -I "$S" "$TMP/a.md" "$TMP/good.md" >"$TMP/o1" 2>&1; rc1=$?
ok "bản đúng: mã thoát 0" '[ $rc1 -eq 0 ]'
ok "bản đúng: nhận trích dẫn rút gọn bằng ..." 'grep -q "không tìm thấy: 0" "$TMP/o1"'
python3 -I "$S" "$TMP/a.md" "$TMP/bad.md" >"$TMP/o2" 2>&1; rc2=$?
ok "bản sai: mã thoát 1" '[ $rc2 -eq 1 ]'
ok "bắt trích dẫn bịa" 'grep -q "no versioning problem" "$TMP/o2"'
ok "bắt số bịa 9999" 'grep -q "9999" "$TMP/o2"'
python3 -I "$S" "$TMP/a.md" "$TMP/good.md" --json | python3 -c 'import json,sys;d=json.load(sys.stdin);assert d["quotes"]==2 and d["numbers_not_found"]==[]'
ok "--json đúng cấu trúc" '[ $? -eq 0 ]'
python3 -I "$S" "$TMP/none.md" "$TMP/good.md" >/dev/null 2>&1; rc3=$?
ok "thiếu file: mã thoát 2" '[ $rc3 -eq 2 ]'
cat > "$TMP/edge-source.md" <<'M'
The first phrase is here. The final phrase is here. He said "Yes".
The value is 12345, the rate is 42%, and the increment is 1.2.
M
cat > "$TMP/edge-digest.md" <<'M'
- “The final phrase... The first phrase”
- "No"
- Values: 234, 12, 2%, and 7.
M
python3 -I "$S" "$TMP/edge-source.md" "$TMP/edge-digest.md" --json >"$TMP/edges.json"; edge_rc=$?
ok "bắt đoạn đảo thứ tự, trích ngắn và số chỉ trùng chuỗi con" '[ "$edge_rc" -eq 1 ] && python3 -c "import json,sys; d=json.load(open(sys.argv[1])); assert len(d[\"quotes_not_found\"])==2 and set(d[\"numbers_not_found\"])=={\"234\",\"12\",\"2%\",\"7\"}" "$TMP/edges.json"'
printf '\377' > "$TMP/invalid.md"
python3 -I "$S" "$TMP/invalid.md" "$TMP/good.md" >/dev/null 2>&1; bad_utf8_rc=$?
ok "UTF-8 lỗi: mã thoát 2" '[ "$bad_utf8_rc" -eq 2 ]'
echo; printf 'TỔNG: %d test · %d PASS · %d FAIL\n' "$((PASS+FAIL))" "$PASS" "$FAIL"
[ "$FAIL" = 0 ]
