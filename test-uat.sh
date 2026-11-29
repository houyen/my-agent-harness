#!/usr/bin/env bash
# Test skills/ba-uat/scripts/uat_from_ac.py: sinh đủ kịch bản từ AC, bỏ qua AC thiếu GWT hoặc còn chỗ giữ chỗ,
# báo FR chưa có AC, ba định dạng đầu ra, lỗi đầu vào.
set -uo pipefail
cd "$(dirname "$0")"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/uat-test.XXXXXX")"; trap 'rm -rf "$TMP"' EXIT
PASS=0; FAIL=0
ok(){ if eval "$2"; then PASS=$((PASS+1)); echo "  ok  $1"; else FAIL=$((FAIL+1)); echo "  NO  $1"; fi; }
S=skills/ba-uat/scripts/uat_from_ac.py
cat > "$TMP/r.md" <<'M'
# Hoàn tiền: yêu cầu
## Yêu cầu chức năng
- FR-1 [S1] Khi khách bấm Hoàn tiền trên đơn đã giao không quá 7 ngày, hệ thống phải tạo yêu cầu hoàn tiền.
  - AC-1.1 GIVEN đơn giao hôm qua WHEN khách bấm Hoàn tiền THEN có một yêu cầu trạng thái "chờ xử lý".
  - AC-1.2 GIVEN đơn giao đúng 7 ngày trước WHEN khách bấm Hoàn tiền THEN yêu cầu được tạo (xác nhận ở Q2).
- FR-2 [S1] Nếu đơn quá 7 ngày, hệ thống phải từ chối.
  - AC-2.1 GIVEN đơn giao 8 ngày trước WHEN khách bấm Hoàn tiền THEN không có yêu cầu nào và màn hình nêu "đã quá 7 ngày".
- FR-3 [suy luận] Hệ thống phải ghi khoản hoàn vào báo cáo cuối ngày.
- FR-4 [S1] Khi khoản trên 5 triệu, hệ thống phải chuyển sang chờ duyệt.
  - AC-4.1 Chưa viết được: chưa có tên trạng thái.
  - AC-4.2 GIVEN khoản `<màn hình CHƯA RÕ>` WHEN tạo yêu cầu THEN chờ duyệt.
  - AC-4.3 GIVEN khoản 5.000.001 đồng WHEN tạo yêu cầu THEN trạng thái là "chờ quản lý duyệt".
  - AC-4.4 Khoản đúng 5 triệu không cần duyệt.
M
o="$(python3 -I "$S" "$TMP/r.md" --format json)"
ok "sinh đúng 3 kịch bản (AC-1.1, 2.1, 4.3)" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);assert [r[\"ac\"] for r in d[\"scenarios\"]]==[\"AC-1.1\",\"AC-2.1\",\"AC-4.3\"]" "$o"'
ok "mã UAT liên tục 001..003" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);assert [r[\"uat\"] for r in d[\"scenarios\"]]==[\"UAT-001\",\"UAT-002\",\"UAT-003\"]" "$o"'
ok "tách đúng GIVEN/WHEN/THEN của AC-1.1" 'python3 -c "import json,sys;r=json.loads(sys.argv[1])[\"scenarios\"][0];assert r[\"precondition\"]==\"đơn giao hôm qua\" and r[\"steps\"]==\"khách bấm Hoàn tiền\" and r[\"expected\"].startswith(\"có một yêu cầu\") and r[\"fr\"]==\"FR-1\"" "$o"'
ok "AC có câu hỏi mở (AC-1.2, Q2) bị bỏ qua và báo lý do" 'python3 -c "import json,sys;n={x[\"id\"]:x[\"reason\"] for x in json.loads(sys.argv[1])[\"not_generated\"]};assert \"giữ chỗ\" in n[\"AC-1.2\"]" "$o"'
ok "AC có placeholder <...> bị bỏ qua" 'python3 -c "import json,sys;n={x[\"id\"]:x[\"reason\"] for x in json.loads(sys.argv[1])[\"not_generated\"]};assert \"AC-4.2\" in n" "$o"'
ok "AC không đủ GWT bị bỏ qua (AC-4.1, AC-4.4)" 'python3 -c "import json,sys;n={x[\"id\"]:x[\"reason\"] for x in json.loads(sys.argv[1])[\"not_generated\"]};assert \"GIVEN\" in n[\"AC-4.4\"] and \"AC-4.1\" in n" "$o"'
ok "FR-3 chưa có AC được báo" 'python3 -c "import json,sys;n={x[\"id\"]:x[\"reason\"] for x in json.loads(sys.argv[1])[\"not_generated\"]};assert \"FR chưa có AC\" in n[\"FR-3\"]" "$o"'
ok "cột kết quả để trống cho người test" 'python3 -c "import json,sys;r=json.loads(sys.argv[1])[\"scenarios\"][0];assert r[\"result\"]==\"\" and r[\"tester\"]==\"\" and r[\"defect\"]==\"\"" "$o"'
ok "md có tiêu đề bảng và dòng tổng" 'out="$(python3 -I "$S" "$TMP/r.md")"; [[ "$out" == "| Mã | FR | AC"* && "$out" == *"3 kịch bản sinh được từ 7 AC và 4 FR."* ]]'
ok "csv có đủ cột và 3 dòng dữ liệu" 'python3 -I "$S" "$TMP/r.md" --format csv | python3 -c "import csv,sys;r=list(csv.DictReader(sys.stdin));assert len(r)==3 and \"precondition\" in r[0]"'
ok "tất định" '[ "$(python3 -I "$S" "$TMP/r.md" --format json)" = "$o" ]'
printf 'chỉ có văn bản thường, không có mã\n' > "$TMP/none.md"; python3 -I "$S" "$TMP/none.md" >/dev/null 2>&1; ok "từ chối tệp không có FR/AC" '[ $? -ne 0 ]'
python3 -I "$S" "$TMP/khong-co.md" >/dev/null 2>&1; ok "từ chối tệp không tồn tại" '[ $? -ne 0 ]'
printf -- '- FR-1 x\n  - AC-1.1 given a when b then c | d\n' > "$TMP/lower.md"; o2="$(python3 -I "$S" "$TMP/lower.md" --format json)"
ok "từ khoá viết thường không được nhận (chỉ GIVEN/WHEN/THEN in hoa)" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);assert d[\"scenarios\"]==[] and d[\"not_generated\"][0][\"id\"]==\"AC-1.1\"" "$o2"'
printf -- '- FR-1 x\n  - AC-1.1 GIVEN a | b WHEN c THEN d\n' > "$TMP/pipe.md"; python3 -I "$S" "$TMP/pipe.md" | grep -q 'a \\| b'; ok "ký tự | trong ô được thoát để không vỡ bảng" '[ $? -eq 0 ]'
echo; echo "TỔNG: $((PASS+FAIL)) test · $PASS PASS · $FAIL FAIL"
[ "$FAIL" -eq 0 ]
