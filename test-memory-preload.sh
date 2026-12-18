#!/usr/bin/env bash
# Test bin/memory-preload.py (CARD-01) và tích hợp bin/harness-events.py knowledgelib (CARD-02):
# matching có dấu/không dấu, ngưỡng chống spam, --max/--max-chars, hook cooldown/fail-open/privacy,
# --check-fidelity/--strict/--json, và luồng preload→fallback trong harness-events.py.
set -uo pipefail
cd "$(dirname "$0")"

TMP="$(mktemp -d "${TMPDIR:-/tmp}/memory-preload-test.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT

export HOME="$TMP/home"
mkdir -p "$HOME"

PASS=0
FAIL=0
ok() {
  if eval "$2"; then
    PASS=$((PASS + 1))
    echo "  ok  $1"
  else
    FAIL=$((FAIL + 1))
    echo "  NO  $1"
  fi
}

TODAY="$(python3 -c 'import datetime; print(datetime.date.today().isoformat())')"
OLD_DATE="$(python3 -c 'import datetime; print((datetime.date.today() - datetime.timedelta(days=250)).isoformat())')"

# ── Fixture 1: project sạch với nhiều self-docs (inline & block list aliases) ──
PROJ="$TMP/proj"
mkdir -p "$PROJ/self-docs/payroll" "$PROJ/self-docs/auth" "$PROJ/self-docs/ops"

cat > "$PROJ/self-docs/payroll/pit-tax.md" <<EOF
---
id: payroll-tax-pit
canonical_question: Cách tính thuế thu nhập cá nhân (PIT) theo biểu lũy tiến
aliases:
  - thuế thu nhập cá nhân
  - tính thuế pit
  - pit calculation
entity_type: rule
domain: payroll > tax
last_verified: ${TODAY}
---
# Thuế thu nhập cá nhân (PIT)

Giảm trừ bản thân 11 triệu/tháng và người phụ thuộc 4.4 triệu/tháng trước khi áp biểu lũy tiến 7 bậc (5% đến 35%). Dữ liệu giữ nguyên verbatim để đối chiếu mã nguồn tính lương.
EOF

cat > "$PROJ/self-docs/auth/jwt-refresh.md" <<EOF
---
id: auth-jwt-refresh
canonical_question: "Cơ chế xoay vòng refresh token cho phiên đăng nhập"
aliases: ["refresh token rotation", "xoay vòng token", "jwt refresh"]
entity_type: architecture_explainer
domain: platform > auth
last_verified: ${TODAY}
---
# JWT Refresh Token

Mỗi lần gọi /auth/refresh sẽ phát hành cặp access/refresh token mới và thu hồi jti cũ ngay trong Redis blacklist trong 7 ngày để chặn replay attack.
EOF

cat > "$PROJ/self-docs/ops/deploy-canary.md" <<EOF
---
id: ops-deploy-canary
canonical_question: Quy trình triển khai canary và rollback dịch vụ payroll
aliases: ["deploy canary", "rollback payroll", "triển khai canary"]
entity_type: runbook
domain: ops > deployment
last_verified: ${TODAY}
---
# Canary Deploy

Đẩy 10% traffic sang pod canary trong 15 phút; nếu p99 latency vượt 400ms hoặc error rate > 1% thì chạy lệnh helm rollback ngay lập tức.
EOF

# File chứa nhiều từ khoá phổ biến chỉ nằm ở body (không nằm trong alias/id/question) để test trần body +3.0
cat > "$PROJ/self-docs/ops/body-noise.md" <<EOF
---
id: ops-silent-archive
canonical_question: Lưu trữ bản ghi kiểm toán lạnh định kỳ hàng quý
aliases: ["cold archive quarterly"]
entity_type: reference
domain: storage > archive
last_verified: ${TODAY}
---
# Body Noise

Tài liệu này nhắc tới alpha bravo charlie delta echo foxtrot golf hotel india juliet kilo lima mike november oscar papa trong phần thân để kiểm tra trần điểm body.
EOF

# File tái hiện lỗi khớp nhầm tiếng Việt theo âm tiết (payment-retry)
mkdir -p "$PROJ/self-docs/payments"
cat > "$PROJ/self-docs/payments/payment-retry.md" <<EOF
---
id: payment-retry
canonical_question: Cách kiểm tra trạng thái thanh toán của đơn hàng?
aliases: [payment retry]
entity_type: runbook
domain: payments > retry
last_verified: ${TODAY}
---
# Payment Retry

Khi giao dịch thanh toán thất bại tạm thời, hệ thống thử lại tối đa 3 lần với exponential backoff trước khi đánh dấu đơn hàng cần đối soát thủ công.
EOF

# 4 file index phải bị loại trừ khỏi discovery & fidelity
for idx in MEMORY_INDEX.md 00-START-HERE.md README.md document-map.md; do
  cat > "$PROJ/self-docs/$idx" <<EOF
# $idx
thuế thu nhập cá nhân refresh token rotation deploy canary
EOF
done

echo "── 1. CLI --prompt matching (có dấu / không dấu / id / --json) ──"
o="$(python3 bin/memory-preload.py --root "$PROJ" --prompt "Làm sao tính thuế thu nhập cá nhân cho nhân viên mới?")"
ok "khớp tiếng Việt có dấu → prefix R19 memory-preload" '[[ "$o" == *"[harness R19 memory-preload]"* ]]'
ok "khớp tiếng Việt có dấu → đúng id + rel_path + last_verified" '[[ "$o" == *"payroll-tax-pit"* && "$o" == *"self-docs/payroll/pit-tax.md"* && "$o" == *"$TODAY"* ]]'
ok "trả về trích đoạn verbatim chính xác" '[[ "$o" == *"Giảm trừ bản thân 11 triệu/tháng"* ]]'
ok "không nhầm file index (MEMORY_INDEX/README)" '[[ "$o" != *"MEMORY_INDEX.md"* && "$o" != *"README.md"* ]]'

o_noaccent="$(python3 bin/memory-preload.py --root "$PROJ" --prompt "huong dan tinh thue thu nhap ca nhan nhanh")"
ok "khớp tiếng Việt không dấu (aliases block-list)" '[[ "$o_noaccent" == *"payroll-tax-pit"* && "$o_noaccent" == *"Giảm trừ bản thân 11 triệu/tháng"* ]]'

o_inline="$(python3 bin/memory-preload.py --root "$PROJ" --prompt "Giải thích cơ chế xoay vong token trong hệ thống")"
ok "khớp inline list aliases (không dấu)" '[[ "$o_inline" == *"auth-jwt-refresh"* && "$o_inline" == *"Redis blacklist"* ]]'

o_id="$(python3 bin/memory-preload.py --root "$PROJ" --prompt "Kiểm tra lại phần auth jwt refresh giúp mình")"
ok "khớp theo id chuẩn hoá -/_ thành khoảng trắng" '[[ "$o_id" == *"auth-jwt-refresh"* ]]'

j="$(python3 bin/memory-preload.py --root "$PROJ" --prompt "tinh thue thu nhap ca nhan" --json)"
ok "--json trả về {root, prompt_len, hits} hợp lệ" 'python3 - "$j" <<PY
import json, sys
d = json.loads(sys.argv[1])
assert "root" in d and d["prompt_len"] > 0 and len(d["hits"]) >= 1
assert d["hits"][0]["id"] == "payroll-tax-pit"
assert d["hits"][0]["score"] >= 6.0
PY'

echo "── 2. Prompt ngắn & lệnh slash ──"
o_short="$(python3 bin/memory-preload.py --root "$PROJ" --prompt "pit tax")"
ok "prompt < 8 ký tự → rỗng" '[ -z "$o_short" ]'
o_slash="$(python3 bin/memory-preload.py --root "$PROJ" --prompt "/plan tính thuế thu nhập cá nhân")"
ok "lệnh bắt đầu bằng / → rỗng" '[ -z "$o_slash" ]'

echo "── 3. Ngưỡng chống spam, trần điểm body & chống khớp nhầm không có alias/id ──"
o_unrel="$(python3 bin/memory-preload.py --root "$PROJ" --prompt "Hôm nay thời tiết Sài Gòn nắng đẹp quá bạn ơi")"
ok "prompt không liên quan → rỗng" '[ -z "$o_unrel" ]'
o_bodyonly="$(python3 bin/memory-preload.py --root "$PROJ" --prompt "alpha bravo charlie delta echo foxtrot golf hotel india juliet")"
ok "chỉ trùng nhiều từ trong body (cap +3.0 < 4.0) → không kích hoạt nhầm" '[ -z "$o_bodyonly" ]'

o_fp1="$(python3 bin/memory-preload.py --root "$PROJ" --prompt "kiểm tra commit này rồi gộp vào main")"
ok "khớp nhầm tiếng Việt #1 (kiểm tra ... không có alias/id) → rỗng" '[ -z "$o_fp1" ]'
o_fp2="$(python3 bin/memory-preload.py --root "$PROJ" --prompt "sửa trạng thái nút bấm trên trang chủ")"
ok "khớp nhầm tiếng Việt #2 (trạng thái ... không có alias/id) → rỗng" '[ -z "$o_fp2" ]'
o_qonly="$(python3 bin/memory-preload.py --root "$PROJ" --prompt "Kiểm tra trạng thái thanh toán của đơn hàng ngay lúc này")"
ok "trùng nhiều token canonical_question nhưng không có alias/id → rỗng" '[ -z "$o_qonly" ]'

o_pay_alias="$(python3 bin/memory-preload.py --root "$PROJ" --prompt "Hướng dẫn xử lý payment retry cho giao dịch lỗi")"
ok "khớp đúng alias (payment retry) → trả về payment-retry" '[[ "$o_pay_alias" == *"payment-retry"* && "$o_pay_alias" == *"exponential backoff"* ]]'
o_pay_id="$(python3 bin/memory-preload.py --root "$PROJ" --prompt "Xem lại tài liệu payment-retry giúp tôi")"
ok "khớp đúng id (payment-retry) → trả về payment-retry" '[[ "$o_pay_id" == *"payment-retry"* && "$o_pay_id" == *"exponential backoff"* ]]'

ok "find_matches trực tiếp: không alias/id (kể cả min_score=0) → [], có alias/id → khớp" 'python3 - "$PROJ" <<PY
import importlib.util, sys
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("memory_preload", "bin/memory-preload.py")
mp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mp)
root = sys.argv[1]
assert mp.find_matches(root, "kiểm tra commit này rồi gộp vào main", min_score=0.0) == []
assert mp.find_matches(root, "Kiểm tra trạng thái thanh toán của đơn hàng ngay lúc này", min_score=0.0) == []
hits_alias = mp.find_matches(root, "Cách xử lý payment retry cho đơn hàng thanh toán")
assert len(hits_alias) == 1 and hits_alias[0]["id"] == "payment-retry"
assert hits_alias[0]["score"] > 6.0  # alias (+6) + canonical_question token ranking
hits_id = mp.find_matches(root, "kiểm tra tài liệu payment-retry")
assert len(hits_id) == 1 and hits_id[0]["id"] == "payment-retry"
PY'

echo "── 4. Giới hạn --max và --max-chars ──"
o_max1="$(python3 bin/memory-preload.py --root "$PROJ" --prompt "tính thuế thu nhập cá nhân rồi deploy canary và xoay vòng token" --max 1 --json)"
ok "--max 1 giới hạn đúng 1 kết quả" 'python3 - "$o_max1" <<PY
import json, sys
d = json.loads(sys.argv[1])
assert len(d["hits"]) == 1
PY'

o_max2="$(python3 bin/memory-preload.py --root "$PROJ" --prompt "tính thuế thu nhập cá nhân rồi deploy canary và xoay vòng token" --max 2 --json)"
ok "--max 2 giới hạn đúng 2 kết quả" 'python3 - "$o_max2" <<PY
import json, sys
d = json.loads(sys.argv[1])
assert len(d["hits"]) == 2
PY'

o_chars="$(python3 bin/memory-preload.py --root "$PROJ" --prompt "tính thuế thu nhập cá nhân" --max-chars 60 --json)"
ok "--max-chars 60 cắt gọn <= 60 ký tự và có dấu …" 'python3 - "$o_chars" <<PY
import json, sys
d = json.loads(sys.argv[1])
ex = d["hits"][0]["excerpt"]
assert len(ex) <= 60, f"len={len(ex)}"
assert ex.endswith("…"), f"excerpt={ex!r}"
PY'

echo "── 5. Hook mode (stdin JSON, cooldown, env off, fail-open, privacy) ──"
STATE="$TMP/preload-state.json"
run_hook() {
  printf '{"prompt":"%s","session_id":"%s"}' "$1" "${2:-s1}" \
    | MEMORY_PRELOAD_STATE="$STATE" CLAUDE_PROJECT_DIR="$PROJ" python3 bin/memory-preload.py
}

h1="$(run_hook "Tôi muốn biết cách tính thuế thu nhập cá nhân bí-mật-xyz" s1)"
ok "hook mode lần 1: in preload block" '[[ "$h1" == *"[harness R19 memory-preload]"* && "$h1" == *"payroll-tax-pit"* ]]'

h2="$(run_hook "Tôi muốn biết cách tính thuế thu nhập cá nhân bí-mật-xyz" s1)"
ok "hook mode cooldown: lặp ngay trong cùng session → im lặng" '[ -z "$h2" ]'

h_other="$(run_hook "Tôi muốn biết cách tính thuế thu nhập cá nhân" s2)"
ok "hook mode session khác (s2): vẫn kích hoạt" '[[ "$h_other" == *"payroll-tax-pit"* ]]'

# Gửi 3 prompt khác trong s1 để vượt COOLDOWN=3
run_hook "prompt trung lap khong lien quan mot hai ba" s1 >/dev/null
run_hook "prompt trung lap khong lien quan bon nam sau" s1 >/dev/null
h_after="$(run_hook "Tôi muốn biết cách tính thuế thu nhập cá nhân" s1)"
ok "hook mode sau khi qua COOLDOWN=3 lượt → kích hoạt lại" '[[ "$h_after" == *"payroll-tax-pit"* ]]'

h_off="$(HARNESS_MEMORY_PRELOAD=off run_hook "Tôi muốn biết cách tính thuế thu nhập cá nhân" s3)"
ok "HARNESS_MEMORY_PRELOAD=off tắt hẳn" '[ -z "$h_off" ]'

h_bad="$(printf '{not-valid-json' | MEMORY_PRELOAD_STATE="$STATE" CLAUDE_PROJECT_DIR="$PROJ" python3 bin/memory-preload.py)"; rc=$?
ok "JSON hỏng: fail-open rc 0, im lặng" '[ "$rc" -eq 0 ] && [ -z "$h_bad" ]'

h_nodir="$(printf '{"prompt":"tính thuế thu nhập cá nhân","session_id":"s4"}' | CLAUDE_PROJECT_DIR="$TMP/does-not-exist" python3 bin/memory-preload.py)"; rc=$?
ok "thư mục không tồn tại: fail-open rc 0, im lặng" '[ "$rc" -eq 0 ] && [ -z "$h_nodir" ]'

ok "state file tồn tại và KHÔNG lưu nội dung prompt" '[ -s "$STATE" ] && ! grep -q "bí-mật-xyz" "$STATE" && ! grep -q "thuế thu nhập" "$STATE"'

echo "── 6. Storage fidelity mode (--check-fidelity / --strict / --json) ──"
python3 bin/memory-preload.py --check-fidelity --root "$PROJ" --strict >/dev/null 2>&1; rc=$?
ok "project sạch: --check-fidelity --strict trả rc 0" '[ "$rc" -eq 0 ]'

DIRTY="$TMP/dirty"
mkdir -p "$DIRTY/self-docs"

cat > "$DIRTY/self-docs/clean.md" <<EOF
---
id: clean-doc
canonical_question: Cách cấu hình connection pool Postgres
aliases: ["postgres pool", "pgbouncer config"]
entity_type: reference
domain: db > postgres
last_verified: ${TODAY}
---
# Postgres Pool

Dùng PgBouncer ở chế độ transaction pooling với max_client_conn=500 và default_pool_size=25 cho mọi service production.
EOF

cat > "$DIRTY/self-docs/no-fm.md" <<EOF
# Thiếu frontmatter
Tài liệu này có nội dung đủ dài trên bốn mươi ký tự nhưng hoàn toàn không có khối frontmatter YAML ở đầu file.
EOF

cat > "$DIRTY/self-docs/no-aliases.md" <<EOF
---
id: no-aliases-doc
canonical_question: Câu hỏi không có aliases
aliases: []
entity_type: reference
domain: core
last_verified: ${TODAY}
---
# No Aliases

Nội dung tài liệu này đủ dài hơn 40 ký tự nhưng danh sách aliases rỗng nên giảm recall khi preload.
EOF

cat > "$DIRTY/self-docs/short-body.md" <<EOF
---
id: short-body-doc
canonical_question: Tài liệu quá ngắn
aliases: ["short doc"]
entity_type: reference
domain: core
last_verified: ${TODAY}
---
# Chỉ có tiêu đề
Xem [link](https://example.com/doc)
EOF

cat > "$DIRTY/self-docs/bad-date.md" <<EOF
---
id: bad-date-doc
canonical_question: Sai định dạng ngày
aliases: ["bad date"]
entity_type: reference
domain: core
last_verified: 17/09/2026
---
# Bad Date

Tài liệu có nội dung đủ dài trên 40 ký tự nhưng trường last_verified không đúng định dạng chuẩn ISO YYYY-MM-DD.
EOF

cat > "$DIRTY/self-docs/stale.md" <<EOF
---
id: stale-doc
canonical_question: Tài liệu đã cũ hơn 180 ngày
aliases: ["stale guide"]
entity_type: runbook
domain: ops
last_verified: ${OLD_DATE}
---
# Stale Doc

Tài liệu này có đầy đủ nội dung hợp lệ nhưng lần xác minh cuối cùng đã cách đây hơn 180 ngày nên bị đánh dấu stale.
EOF

# File index thiếu frontmatter vẫn được miễn trừ
printf '# Index\n' > "$DIRTY/self-docs/MEMORY_INDEX.md"

fid_out="$(python3 bin/memory-preload.py --check-fidelity --root "$DIRTY" --json)"; rc_default=$?
ok "--check-fidelity mặc định trả rc 0 dù có lỗi" '[ "$rc_default" -eq 0 ]'

python3 bin/memory-preload.py --check-fidelity --root "$DIRTY" --strict >/dev/null 2>&1; rc_strict=$?
ok "--check-fidelity --strict trả rc 1 khi có lỗi" '[ "$rc_strict" -eq 1 ]'

ok "--check-fidelity bắt đủ 5 loại lỗi và loại trừ MEMORY_INDEX.md" 'python3 - "$fid_out" <<PY
import json, sys
d = json.loads(sys.argv[1])
assert d["checked"] == 6, d["checked"]
by_file = {}
for issue in d["issues"]:
    by_file.setdefault(issue["file"], set()).add(issue["code"])
assert "self-docs/clean.md" not in by_file, f"clean flagged: {by_file}"
assert "self-docs/MEMORY_INDEX.md" not in by_file
assert "missing-frontmatter" in by_file.get("self-docs/no-fm.md", set())
assert "missing-aliases" in by_file.get("self-docs/no-aliases.md", set())
assert "short-body" in by_file.get("self-docs/short-body.md", set())
assert "missing-or-invalid-date" in by_file.get("self-docs/bad-date.md", set())
assert "stale-doc" in by_file.get("self-docs/stale.md", set())
PY'

echo "── 7. Tích hợp bin/harness-events.py knowledgelib (CARD-02) ──"
EV_STATE="$TMP/ev-state.json"

ev1="$(printf '{"prompt":"Cách tính thuế thu nhập cá nhân như thế nào?","session_id":"ev1"}' \
  | HOME="$HOME" MEMORY_PRELOAD_STATE="$EV_STATE" HARNESS_KNOWLEDGELIB=off LLMWIKI_KNOWLEDGELIB_GATE_EVERY=1 \
    CLAUDE_PROJECT_DIR="$PROJ" python3 bin/harness-events.py knowledgelib)"
ok "harness-events knowledgelib: khớp self-docs → in memory-preload dù KHÔNG có MCP" \
  '[[ "$ev1" == *"[harness R19 memory-preload]"* && "$ev1" == *"payroll-tax-pit"* && "$ev1" != *"knowledgelib-nudge"* ]]'

ev1_mcp="$(printf '{"prompt":"Cách tính thuế thu nhập cá nhân như thế nào?","session_id":"ev2"}' \
  | HOME="$HOME" MEMORY_PRELOAD_STATE="$EV_STATE" HARNESS_KNOWLEDGELIB=on LLMWIKI_KNOWLEDGELIB_GATE_EVERY=1 \
    CLAUDE_PROJECT_DIR="$PROJ" python3 bin/harness-events.py knowledgelib)"
ok "harness-events knowledgelib: đã hit preload → dừng ngay, KHÔNG nhắc thêm knowledgelib-nudge" \
  '[[ "$ev1_mcp" == *"[harness R19 memory-preload]"* && "$ev1_mcp" != *"knowledgelib-nudge"* ]]'

ev_miss="$(printf '{"prompt":"Hôm nay thời tiết Sài Gòn thế nào bạn ơi?","session_id":"ev3"}' \
  | HOME="$HOME" MEMORY_PRELOAD_STATE="$EV_STATE" HARNESS_KNOWLEDGELIB=on LLMWIKI_KNOWLEDGELIB_GATE_EVERY=1 \
    CLAUDE_PROJECT_DIR="$PROJ" python3 bin/harness-events.py knowledgelib)"
ok "harness-events knowledgelib: không khớp + HARNESS_KNOWLEDGELIB=on → rơi về knowledgelib-nudge" \
  '[[ "$ev_miss" == *"[harness R19 knowledgelib-nudge]"* && "$ev_miss" != *"memory-preload"* ]]'

ev_off="$(printf '{"prompt":"Cách tính thuế thu nhập cá nhân như thế nào?","session_id":"ev4"}' \
  | HOME="$HOME" MEMORY_PRELOAD_STATE="$EV_STATE" HARNESS_MEMORY_PRELOAD=off HARNESS_KNOWLEDGELIB=on LLMWIKI_KNOWLEDGELIB_GATE_EVERY=1 \
    CLAUDE_PROJECT_DIR="$PROJ" python3 bin/harness-events.py knowledgelib)"
ok "harness-events knowledgelib: HARNESS_MEMORY_PRELOAD=off → bỏ qua preload, rơi về knowledgelib-nudge" \
  '[[ "$ev_off" == *"[harness R19 knowledgelib-nudge]"* && "$ev_off" != *"memory-preload"* ]]'

ev_fp1="$(printf '{"prompt":"kiểm tra commit này rồi gộp vào main","session_id":"ev5"}' \
  | HOME="$HOME" MEMORY_PRELOAD_STATE="$EV_STATE" HARNESS_KNOWLEDGELIB=on LLMWIKI_KNOWLEDGELIB_GATE_EVERY=1 \
    CLAUDE_PROJECT_DIR="$PROJ" python3 bin/harness-events.py knowledgelib)"
ok "harness-events knowledgelib: prompt khớp nhầm #1 không in memory-preload" \
  '[[ "$ev_fp1" != *"[harness R19 memory-preload]"* && "$ev_fp1" != *"payment-retry"* ]]'

ev_fp2="$(printf '{"prompt":"sửa trạng thái nút bấm trên trang chủ","session_id":"ev6"}' \
  | HOME="$HOME" MEMORY_PRELOAD_STATE="$EV_STATE" HARNESS_KNOWLEDGELIB=off LLMWIKI_KNOWLEDGELIB_GATE_EVERY=1 \
    CLAUDE_PROJECT_DIR="$PROJ" python3 bin/harness-events.py knowledgelib)"
ok "harness-events knowledgelib: prompt khớp nhầm #2 không in memory-preload" \
  '[ -z "$ev_fp2" ]'

echo
echo "TỔNG: $((PASS + FAIL)) test · $PASS PASS · $FAIL FAIL"
[ "$FAIL" -eq 0 ]
