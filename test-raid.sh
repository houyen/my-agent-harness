#!/usr/bin/env bash
# Test skills/ba-raid-log/scripts/raid_report.py: điểm rủi ro đúng số tay, sắp xếp, quá hạn, giả định cũ, thiếu trường, lỗi đầu vào.
set -uo pipefail
cd "$(dirname "$0")"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/raid-test.XXXXXX")"; trap 'rm -rf "$TMP"' EXIT
PASS=0; FAIL=0
ok(){ if eval "$2"; then PASS=$((PASS+1)); echo "  ok  $1"; else FAIL=$((FAIL+1)); echo "  NO  $1"; fi; }
S=skills/ba-raid-log/scripts/raid_report.py
cat > "$TMP/r.json" <<'J'
{"project":"P","risks":[
 {"id":"R1","title":"nhà cung cấp SMS chậm","probability":4,"impact":5,"owner":"PM","due":"2026-11-20","status":"open"},
 {"id":"R2","title":"đổi nhân sự","probability":2,"impact":2,"owner":"PM","due":"2026-12-30","status":"mitigating"},
 {"id":"R3","title":"đã xử lý","probability":5,"impact":5,"owner":"PM","due":"2026-11-01","status":"closed"},
 {"id":"R4","title":"khách đổi phạm vi","probability":3,"impact":4,"status":"open"}],
 "assumptions":[
 {"id":"A1","text":"khách cung cấp dữ liệu mẫu","owner":"BA","validate_by":"2026-11-15","status":"open"},
 {"id":"A2","text":"dùng cloud của khách","owner":"SA","validate_by":"2026-12-15","status":"open"},
 {"id":"A3","text":"đã kiểm","owner":"BA","validate_by":"2026-11-01","status":"validated"}],
 "issues":[
 {"id":"I1","title":"môi trường UAT chưa sẵn sàng","severity":"high","owner":"DevOps","due":"2026-11-25","status":"open"},
 {"id":"I2","title":"lỗi giao diện nhỏ","severity":"low","owner":"Dev","due":"2026-11-10","status":"open"},
 {"id":"I3","title":"nghiêm trọng đã đóng","severity":"critical","owner":"Dev","due":"2026-11-10","status":"closed"}],
 "dependencies":[{"id":"D1","title":"API thanh toán của đối tác","owner":"PM","due":"2026-11-28","status":"open"}]}
J
# R1=20 rất cao; R4=12 cao; R2=4 thấp; R3 đã đóng không liệt kê
o="$(python3 -I "$S" "$TMP/r.json" --today 2026-11-30 --format json)"
ok "chỉ rủi ro mở, xếp điểm giảm dần R1,R4,R2" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);assert [r[\"id\"] for r in d[\"risks\"]]==[\"R1\",\"R4\",\"R2\"]" "$o"'
ok "điểm và mức: 20 rất cao, 12 cao, 4 thấp" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);m={r[\"id\"]:(r[\"score\"],r[\"band\"]) for r in d[\"risks\"]};assert m=={\"R1\":(20,\"rất cao\"),\"R4\":(12,\"cao\"),\"R2\":(4,\"thấp\")}" "$o"'
ok "quá hạn: R1 trễ 10, I1 trễ 5, I2 trễ 20, D1 trễ 2" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);m={x[\"id\"]:x[\"days_late\"] for x in d[\"overdue\"]};assert m=={\"R1\":10,\"I1\":5,\"I2\":20,\"D1\":2}" "$o"'
ok "mục đã đóng không bị tính quá hạn" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);ids={x[\"id\"] for x in d[\"overdue\"]};assert \"R3\" not in ids and \"I3\" not in ids" "$o"'
ok "giả định mở quá hạn kiểm: chỉ A1 (trễ 15)" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);assert d[\"stale_assumptions\"]==[{\"id\":\"A1\",\"text\":\"khách cung cấp dữ liệu mẫu\",\"days_past\":15}]" "$o"'
ok "R4 thiếu owner và due" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);m={(x[\"id\"],x[\"missing\"]) for x in d[\"missing\"]};assert (\"R4\",\"owner\") in m and (\"R4\",\"due\") in m" "$o"'
ok "vấn đề nghiêm trọng/cao còn mở: chỉ I1" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);assert [x[\"id\"] for x in d[\"open_issues_high\"]]==[\"I1\"]" "$o"'
ok "tóm tắt đúng" 'python3 -c "import json,sys;s=json.loads(sys.argv[1])[\"summary\"];assert s[\"open_risks\"]==3 and s[\"risks_very_high_or_high\"]==2 and s[\"overdue_items\"]==4 and s[\"stale_assumptions\"]==1 and s[\"open_high_issues\"]==1" "$o"'
ok "tất định theo --today" '[ "$(python3 -I "$S" "$TMP/r.json" --today 2026-11-30 --format json)" = "$o" ]'
ok "--format md có tiêu đề và bảng" '[[ "$(python3 -I "$S" "$TMP/r.json" --today 2026-11-30)" == "# RAID P · 2026-11-30"* ]]'
echo '{"risks":[{"id":"R1","probability":1,"impact":1,"status":"open"}],"bands":[[1,"một"],[10,"mười"]]}' > "$TMP/b.json"
ok "ngưỡng tuỳ chỉnh trong 'bands'" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);assert d[\"risks\"][0][\"band\"]==\"một\"" "$(python3 -I "$S" "$TMP/b.json" --today 2026-11-30 --format json)"'
bad(){ python3 -I "$S" "$1" --today 2026-11-30 >/dev/null 2>&1; [ $? -ne 0 ]; }
echo '{"risks":[{"id":"R1","probability":6,"impact":1}]}' > "$TMP/b1.json"; ok "từ chối xác suất ngoài 1..5" 'bad "$TMP/b1.json"'
echo '{"risks":[{"id":"R1","probability":2.5,"impact":1}]}' > "$TMP/b2.json"; ok "từ chối xác suất không nguyên" 'bad "$TMP/b2.json"'
echo '{"issues":[{"id":"I1","severity":"urgent"}]}' > "$TMP/b3.json"; ok "từ chối severity lạ" 'bad "$TMP/b3.json"'
echo '{"risks":[{"id":"X","probability":1,"impact":1}],"issues":[{"id":"X","severity":"low"}]}' > "$TMP/b4.json"; ok "từ chối id trùng giữa các nhóm" 'bad "$TMP/b4.json"'
echo '{"issues":[{"id":"I1","severity":"low","due":"30/11/2026"}]}' > "$TMP/b5.json"; ok "từ chối ngày sai định dạng" 'bad "$TMP/b5.json"'
echo 'khong phai json' > "$TMP/b6.json"; ok "từ chối JSON hỏng" 'bad "$TMP/b6.json"'
python3 -I "$S" "$TMP/r.json" --today 30-11-2026 >/dev/null 2>&1; ok "từ chối --today sai định dạng" '[ $? -ne 0 ]'
cat > "$TMP/u.json" <<'J'
{"risks":[{"id":"R1","title":"đã chấm","probability":2,"impact":3,"owner":"PM","due":"2026-12-30"},
          {"id":"R2","title":"chưa chấm cả hai","owner":"PM","due":"2026-12-30"},
          {"id":"R3","title":"thiếu tác động","probability":4,"owner":"PM","due":"2026-12-30"}],
 "issues":[{"id":"I1","title":"chưa rõ mức","owner":"Dev","due":"2026-12-30"}]}
J
u="$(python3 -I "$S" "$TMP/u.json" --today 2026-11-30 --format json)"
ok "rủi ro chưa chấm không bị bỏ: R2, R3 vào danh sách riêng" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);m={x[\"id\"]:x[\"missing\"] for x in d[\"unscored_risks\"]};assert m=={\"R2\":[\"probability\",\"impact\"],\"R3\":[\"impact\"]}" "$u"'
ok "rủi ro đã chấm vẫn xếp điểm (R1 = 6)" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);assert [(r[\"id\"],r[\"score\"]) for r in d[\"risks\"]]==[(\"R1\",6)]" "$u"'
ok "vấn đề thiếu severity vào danh sách chưa xác định mức" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);assert [x[\"id\"] for x in d[\"unrated_issues\"]]==[\"I1\"]" "$u"'
ok "tóm tắt: 3 rủi ro mở, 2 chưa chấm, 1 vấn đề chưa rõ mức" 'python3 -c "import json,sys;s=json.loads(sys.argv[1])[\"summary\"];assert s[\"open_risks\"]==3 and s[\"unscored_risks\"]==2 and s[\"unrated_issues\"]==1" "$u"'
ok "md có mục rủi ro chưa chấm" '[[ "$(python3 -I "$S" "$TMP/u.json" --today 2026-11-30)" == *"Rủi ro chưa chấm điểm"* ]]'
echo; echo "TỔNG: $((PASS+FAIL)) test · $PASS PASS · $FAIL FAIL"
[ "$FAIL" -eq 0 ]
