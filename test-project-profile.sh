#!/usr/bin/env bash
# Test skills/ba-project-setup/scripts/project_profile.py: đọc đúng, bắt khoá/giá trị sai, kiểm chéo, điều chỉnh theo skill.
set -uo pipefail
cd "$(dirname "$0")"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/proj-test.XXXXXX")"; trap 'rm -rf "$TMP"' EXIT
PASS=0; FAIL=0
ok(){ if eval "$2"; then PASS=$((PASS+1)); echo "  ok  $1"; else FAIL=$((FAIL+1)); echo "  NO  $1"; fi; }
S=skills/ba-project-setup/scripts/project_profile.py
j(){ python3 -I "$S" "$1" --format json "${@:2}"; }
cat > "$TMP/agile.md" <<'M'
# dự án mẫu
project: Nhắc lịch
delivery_model: agile
contract: time_and_materials
acceptance: per_sprint
change_control: backlog_reorder
product_owner: client
sprint_length_days: 14
definition_of_done: "Code review xong, test tự động xanh, demo được"
requirements_style: user_stories
M
o="$(j "$TMP/agile.md")"
ok "mặc định giữ JSON tiếng Việt trước đây" '[ "$(j "$TMP/agile.md")" = "$(j "$TMP/agile.md" --lang vi)" ]'
ok "đọc đúng hồ sơ agile" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);p=d[\"profile\"];assert p[\"delivery_model\"]==\"agile\" and p[\"sprint_length_days\"]==\"14\" and p[\"definition_of_done\"].startswith(\"Code review\") and d[\"errors\"]==[]" "$o"'
ok "agile nhất quán: không cảnh báo warn" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);assert [x for x in d[\"findings\"] if x[\"level\"]==\"warn\"]==[]" "$o"'
ok "agile + per_sprint: ba-uat nói UAT theo sprint" 'python3 -c "import json,sys;a=json.loads(sys.argv[1])[\"adjustments\"];assert \"theo từng sprint\" in a[\"ba-uat\"][0]" "$o"'
ok "agile + backlog_reorder: ba-change-request nói sắp xếp lại backlog" 'python3 -c "import json,sys;a=json.loads(sys.argv[1])[\"adjustments\"];assert \"sắp xếp lại backlog\" in a[\"ba-change-request\"][0]" "$o"'
ok "--skill lọc đúng một skill" 'python3 -c "import json,sys;a=json.loads(sys.argv[1])[\"adjustments\"];assert list(a)==[\"ba-uat\"]" "$(j "$TMP/agile.md" --skill ba-uat)"'
cat > "$TMP/wf.md" <<'M'
project: Cổng thanh toán
delivery_model: waterfall
contract: fixed_price
acceptance: end_of_project
change_control: formal_cr
product_owner: client
M
w="$(j "$TMP/wf.md")"
ok "waterfall + formal_cr: mọi thay đổi qua phiếu CR" 'python3 -c "import json,sys;a=json.loads(sys.argv[1])[\"adjustments\"];assert \"phiếu CR\" in a[\"ba-change-request\"][0] and \"bước riêng ở cuối\" in a[\"ba-uat\"][0]" "$w"'
ok "trọn gói: ba-estimate-proposal nhắc yêu cầu đã chốt và CR" 'python3 -c "import json,sys;a=json.loads(sys.argv[1])[\"adjustments\"];assert \"Trọn gói\" in a[\"ba-estimate-proposal\"][0]" "$w"'
w2="$(python3 -I "$S" "$TMP/wf.md")"; ok "định dạng md có tiêu đề" '[[ "$w2" == "# Mô hình giao hàng: Cổng thanh toán"* ]]'
w2en="$(python3 -I "$S" "$TMP/wf.md" --lang en)"; ok "--lang en đổi tiêu đề Markdown" '[[ "$w2en" == "# Delivery model: Cổng thanh toán"* ]]'
cat > "$TMP/contract.md" <<'M'
delivery_model: hybrid
contract: fixed_price
change_control: backlog_reorder
acceptance: per_milestone
sprint_length_days: 14
definition_of_done: reviewed
M
oen="$(j "$TMP/contract.md" --lang en)"
ok "--lang en dịch cảnh báo, adjustment và giữ mã" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);f={x[\"code\"]:x[\"message\"] for x in d[\"findings\"]};a=d[\"adjustments\"][\"ba-change-request\"][0];assert f[\"contract_vs_change\"].startswith(\"fixed-scope fixed-price\") and a.startswith(\"A requirement change\") and d[\"errors\"]==[]" "$oen"'
ok "--lang en không đổi hồ sơ, enum hoặc schema JSON" 'python3 -c "import json,sys;vi=json.loads(sys.argv[1]);en=json.loads(sys.argv[2]);assert vi[\"profile\"]==en[\"profile\"] and vi.keys()==en.keys() and vi[\"profile\"][\"delivery_model\"]==en[\"profile\"][\"delivery_model\"]" "$(j "$TMP/contract.md")" "$oen"'
chk(){ cat > "$TMP/c.md"; j "$TMP/c.md"; }
o="$(printf 'delivery_model: agile\nacceptance: end_of_project\n' | chk)"
ok "agile + nghiệm thu cuối: cảnh báo late_acceptance, thiếu sprint và DoD" 'python3 -c "import json,sys;c={x[\"code\"] for x in json.loads(sys.argv[1])[\"findings\"]};assert {\"late_acceptance\",\"no_sprint_length\",\"no_dod\"}<=c" "$o"'
o="$(printf 'delivery_model: waterfall\nacceptance: per_sprint\n' | chk)"; ok "waterfall + per_sprint: cảnh báo inconsistent" 'python3 -c "import json,sys;c={x[\"code\"] for x in json.loads(sys.argv[1])[\"findings\"]};assert \"inconsistent\" in c" "$o"'
o="$(printf 'delivery_model: hybrid\ncontract: fixed_price\nchange_control: backlog_reorder\nsprint_length_days: 14\ndefinition_of_done: x\n' | chk)"; ok "trọn gói + chỉ sắp xếp backlog: cảnh báo hợp đồng" 'python3 -c "import json,sys;c={x[\"code\"] for x in json.loads(sys.argv[1])[\"findings\"]};assert \"contract_vs_change\" in c" "$o"'
o="$(printf 'delivery_model: agile\nsprint_length_days: 45\ndefinition_of_done: x\n' | chk)"; ok "sprint 45 ngày: cảnh báo vượt một tháng" 'python3 -c "import json,sys;c={x[\"code\"] for x in json.loads(sys.argv[1])[\"findings\"]};assert \"long_sprint\" in c" "$o"'
o="$(printf 'delivery_model: agile\nproduct_owner: vendor_proxy\nsprint_length_days: 14\ndefinition_of_done: x\n' | chk)"; ok "PO là vendor_proxy: cảnh báo trách nhiệm thuộc PO" 'python3 -c "import json,sys;c={x[\"code\"] for x in json.loads(sys.argv[1])[\"findings\"]};assert \"proxy_po\" in c" "$o"'
o="$(printf 'delivery_model: agile\ncontract: fixed_price\nchange_control: formal_cr\nsprint_length_days: 14\ndefinition_of_done: x\n' | chk)"; ok "agile + trọn gói + CR: gợi ý hybrid ở mức info" 'python3 -c "import json,sys;f={x[\"code\"]:x[\"level\"] for x in json.loads(sys.argv[1])[\"findings\"]};assert f[\"maybe_hybrid\"]==\"info\"" "$o"'
bad(){ printf '%b' "$1" > "$TMP/b.md"; python3 -I "$S" "$TMP/b.md" >/dev/null 2>&1; [ $? -ne 0 ]; }
ok "thiếu delivery_model: lỗi" 'bad "project: x\n"'
ok "giá trị lạ: lỗi" 'bad "delivery_model: scrumfall\n"'
ok "khoá lạ: lỗi" 'bad "delivery_model: agile\nmau_sac: do\n"'
ok "khoá trùng: lỗi" 'bad "delivery_model: agile\ndelivery_model: waterfall\n"'
ok "sprint_length_days không phải số: lỗi" 'bad "delivery_model: agile\nsprint_length_days: hai tuần\n"'
ok "dòng sai dạng: lỗi" 'bad "delivery_model agile\n"'
printf 'delivery_model agile\n' > "$TMP/b.md"; ben="$(python3 -I "$S" "$TMP/b.md" --lang en 2>&1)"; ben_rc=$?; ok "--lang en dịch lỗi xác thực nhưng vẫn exit 1" '[[ "$ben_rc" -eq 1 ]] && [[ "$ben" == *"expected"*"format"* ]]'
python3 -I "$S" "$TMP/khong-co.md" >/dev/null 2>&1; ok "tệp không tồn tại: lỗi" '[ $? -ne 0 ]'
ok "tất định" '[ "$(j "$TMP/agile.md")" = "$(j "$TMP/agile.md")" ]'
cat > "$TMP/hy.md" <<'M'
project: Cổng đặt lịch
delivery_model: hybrid
contract: fixed_must_tm_rest
acceptance: per_sprint, per_milestone
change_control: hybrid
product_owner: client
requirements_style: both
sprint_length_days: 14
definition_of_done: "Review xong, test tự động xanh, demo được"
M
h="$(j "$TMP/hy.md")"
ok "hybrid hai tầng nghiệm thu: đọc đúng, không lỗi, không cảnh báo warn" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);assert d[\"errors\"]==[] and [x for x in d[\"findings\"] if x[\"level\"]==\"warn\"]==[]" "$h"'
ok "hybrid hai tầng: ba-uat mô tả cả tầng sprint và tầng hợp đồng" 'python3 -c "import json,sys;a=json.loads(sys.argv[1])[\"adjustments\"][\"ba-uat\"][0];assert \"Nghiệm thu hai tầng\" in a and \"per_milestone\" in a and \"lần đầu khách thấy\" in a" "$h"'
hen="$(j "$TMP/hy.md" --lang en)"; ok "--lang en dịch adjustment nghiệm thu hai tầng, giữ enum" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);a=d[\"adjustments\"][\"ba-uat\"][0];assert a.startswith(\"Two-tier acceptance.\") and \"per_milestone\" in a and d[\"profile\"][\"acceptance\"]==\"per_sprint, per_milestone\"" "$hen"'
ok "fixed_must_tm_rest: ba-estimate-proposal nêu ranh giới Must và phần còn lại" 'python3 -c "import json,sys;a=json.loads(sys.argv[1])[\"adjustments\"][\"ba-estimate-proposal\"][0];assert \"ranh giới Must\" in a" "$h"'
ok "hybrid: po-prioritize nói Must cố định, Should/Could linh hoạt" 'python3 -c "import json,sys;a=json.loads(sys.argv[1])[\"adjustments\"][\"po-prioritize\"][0];assert \"Must theo hợp đồng giữ cố định\" in a" "$h"'
ok "hybrid: ba-requirements nói phần cố định làm đầy đủ, phần còn lại backlog ngắn" 'python3 -c "import json,sys;a=json.loads(sys.argv[1])[\"adjustments\"][\"ba-requirements\"];assert any(\"phạm vi khung cố định\" in x for x in a)" "$h"'
o="$(printf 'delivery_model: hybrid\nacceptance: end_of_project\nsprint_length_days: 14\ndefinition_of_done: x\n' | chk)"
ok "hybrid giao theo sprint mà không có tầng nghiệm thu sprint: info" 'python3 -c "import json,sys;f={x[\"code\"]:x[\"level\"] for x in json.loads(sys.argv[1])[\"findings\"]};assert f[\"hybrid_no_sprint_tier\"]==\"info\"" "$o"'
ok "acceptance nhiều giá trị: giá trị lạ trong danh sách bị bắt" 'bad "delivery_model: hybrid\nacceptance: per_sprint, per_year\n"'
ok "acceptance nhiều giá trị: giá trị lặp bị bắt" 'bad "delivery_model: hybrid\nacceptance: per_sprint, per_sprint\n"'
ok "khoá khác (contract) không cho nhiều giá trị" 'bad "delivery_model: hybrid\ncontract: fixed_price, time_and_materials\n"'
echo; echo "TỔNG: $((PASS+FAIL)) test · $PASS PASS · $FAIL FAIL"
[ "$FAIL" -eq 0 ]
