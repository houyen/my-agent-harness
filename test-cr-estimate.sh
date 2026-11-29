#!/usr/bin/env bash
# Test skills/ba-change-request/scripts/cr_estimate.py: PERT và chi phí đúng số tay, ngưỡng duyệt, cảnh báo, lỗi đầu vào.
set -uo pipefail
cd "$(dirname "$0")"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/cr-test.XXXXXX")"; trap 'rm -rf "$TMP"' EXIT
PASS=0; FAIL=0
ok(){ if eval "$2"; then PASS=$((PASS+1)); echo "  ok  $1"; else FAIL=$((FAIL+1)); echo "  NO  $1"; fi; }
S=skills/ba-change-request/scripts/cr_estimate.py
cat > "$TMP/e.json" <<'J'
{"currency":"USD","contingency_pct":10,"approval_threshold":2000,
 "rates":{"dev":400,"qa":300},"team":{"dev":2,"qa":1},
 "items":[{"id":"A","role":"dev","min":2,"likely":3,"max":6},
          {"id":"B","role":"dev","min":1,"likely":2,"max":3},
          {"id":"C","role":"qa","min":1,"likely":1,"max":4}]}
J
# tay: A=(2+12+6)/6=3.3333 ; B=(1+8+3)/6=2 ; C=(1+4+4)/6=1.5
# dev exp=5.3333 cost=2133.33 ; qa exp=1.5 cost=450 ; tổng 2583.33 ; +10% = 2841.67
# min: dev 3*400=1200 + qa 1*300=300 =1500 ; max: dev 9*400=3600 + qa 4*300=1200 = 4800
# lịch: dev 5.3333/2=2.6667 ; qa 1.5/1=1.5 -> max 2.7
o="$(python3 -I "$S" "$TMP/e.json")"
ok "PERT từng mục đúng" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);m={r[\"id\"]:r[\"expected_days\"] for r in d[\"items\"]};assert m==({\"A\":3.33,\"B\":2.0,\"C\":1.5})" "$o"'
ok "chi phí kỳ vọng 2583.33, cộng dự phòng 2841.67" 'python3 -c "import json,sys;c=json.loads(sys.argv[1])[\"cost\"];assert c[\"expected\"]==2583.33 and c[\"expected_with_contingency\"]==2841.67" "$o"'
ok "lạc quan 1500, bi quan 4800" 'python3 -c "import json,sys;c=json.loads(sys.argv[1])[\"cost\"];assert c[\"optimistic\"]==1500 and c[\"pessimistic\"]==4800" "$o"'
ok "thời gian lịch 2.7 ngày" 'python3 -c "import json,sys;assert json.loads(sys.argv[1])[\"calendar_days_if_parallel\"]==2.7" "$o"'
ok "vượt ngưỡng duyệt 2000" 'python3 -c "import json,sys;assert json.loads(sys.argv[1])[\"needs_higher_approval\"] is True" "$o"'
ok "cảnh báo khoảng rộng (C: 1 → 4)" 'python3 -c "import json,sys;w=json.loads(sys.argv[1])[\"warnings\"];assert any(x.startswith(\"C:\") for x in w)" "$o"'
ok "tất định" '[ "$(python3 -I "$S" "$TMP/e.json")" = "$o" ]'
ok "--format md có bảng" '[[ "$(python3 -I "$S" "$TMP/e.json" --format md)" == "| Vai trò"* ]]'
bad(){ python3 -I "$S" "$1" >/dev/null 2>&1; [ $? -ne 0 ]; }
echo '{"rates":{"dev":1},"items":[{"id":"A","role":"ops","min":1,"likely":1,"max":1}]}' > "$TMP/b1.json"; ok "từ chối vai trò không có đơn giá" 'bad "$TMP/b1.json"'
echo '{"rates":{"dev":1},"items":[{"id":"A","role":"dev","min":3,"likely":2,"max":4}]}' > "$TMP/b2.json"; ok "từ chối min > likely" 'bad "$TMP/b2.json"'
echo '{"rates":{"dev":1},"items":[{"id":"A","role":"dev","min":1,"likely":"hai","max":4}]}' > "$TMP/b3.json"; ok "từ chối giá trị không phải số" 'bad "$TMP/b3.json"'
echo '{"rates":{"dev":-5},"items":[{"id":"A","role":"dev","min":1,"likely":1,"max":1}]}' > "$TMP/b4.json"; ok "từ chối đơn giá âm" 'bad "$TMP/b4.json"'
echo '{"rates":{"dev":1},"items":[{"id":"A","role":"dev","min":1,"likely":1,"max":1},{"id":"A","role":"dev","min":1,"likely":1,"max":1}]}' > "$TMP/b5.json"; ok "từ chối id trùng" 'bad "$TMP/b5.json"'
echo 'khong phai json' > "$TMP/b6.json"; ok "từ chối JSON hỏng" 'bad "$TMP/b6.json"'
echo '{"rates":{"dev":1},"items":[{"id":"A","role":"dev","min":1,"likely":1,"max":1}],"contingency_pct":-1}' > "$TMP/b7.json"; ok "từ chối dự phòng âm" 'bad "$TMP/b7.json"'
echo; echo "TỔNG: $((PASS+FAIL)) test · $PASS PASS · $FAIL FAIL"
[ "$FAIL" -eq 0 ]
