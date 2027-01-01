#!/usr/bin/env bash
# Test bin/skill-hint.py: khớp có dấu/không dấu, bỏ qua lệnh /, cooldown, tối đa 2 gợi ý,
# lỗi/JSON hỏng thì im lặng rc 0, và mọi skill trong skill-hints.json có thật.
set -uo pipefail
cd "$(dirname "$0")"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/hint-test.XXXXXX")"; trap 'rm -rf "$TMP"' EXIT
export HOME="$TMP/home"; mkdir -p "$HOME"
export SKILL_HINT_STATE="$TMP/state.json"
PASS=0; FAIL=0
ok(){ if eval "$2"; then PASS=$((PASS+1)); echo "  ok  $1"; else FAIL=$((FAIL+1)); echo "  NO  $1"; fi; }
run(){ printf '{"prompt":"%s","session_id":"%s"}' "$1" "${2:-s1}" | python3 bin/skill-hint.py; }

o="$(run 'tôi muốn viết spec cho tính năng mới')"
ok "khớp có dấu → to-spec" '[[ "$o" == *"/to-spec"* ]]'
o="$(run 'toi can viet spec cho tinh nang' s2)"
ok "khớp không dấu" '[[ "$o" == *"/to-spec"* ]]'
o="$(run '/plan viết spec' s3)"
ok "lệnh bắt đầu bằng / thì im" '[ -z "$o" ]'
o="$(run 'xin chào bạn' s4)"
ok "không khớp thì im" '[ -z "$o" ]'
o="$(run 'sự cố' s5)"
ok "prompt quá ngắn thì im" '[ -z "$o" ]'
o="$(run 'two regressions were reported today' s6)"
ok "không khớp giữa từ (regressions ≠ regression)" '[ -z "$o" ]'
first="$(run 'xử lý sự cố khi build dự án này' s7)"
o="$(run 'xử lý sự cố khi build dự án này' s7)"
ok "cooldown: lần đầu gợi ý, lần ngay sau không lặp" '[[ "$first" == *"/orca-issue"* ]] && [ -z "$o" ]'
o="$(run 'review code rồi viết spec và chia ticket cho tôi' s8)"
ok "tối đa 2 gợi ý" '[ "$(grep -c "^- /" <<<"$o")" -le 2 ] && [ "$(grep -c "^- /" <<<"$o")" -ge 1 ]'
o="$(printf 'khong phai json' | python3 bin/skill-hint.py)"; rc=$?
ok "JSON hỏng: rc 0, im" '[ "$rc" -eq 0 ] && [ -z "$o" ]'
o="$(SKILL_HINTS_FILE="$TMP/khong-co.json" run 'viết spec cho tôi nhé' s9)"; rc=$?
ok "thiếu file hints: rc 0, im" '[ "$rc" -eq 0 ] && [ -z "$o" ]'
o="$(SKILL_HINT_OFF=1 run 'viết spec cho tôi nhé' s10)"
ok "SKILL_HINT_OFF=1 tắt hẳn" '[ -z "$o" ]'

# Nhiễu board/ticket: câu trao đổi thường ngày phải im lặng (không gợi ý 4 skill hay nhiễu)
o="$(run 'trên board backlog đang còn task nào chờ thực hiện' s11)"
ok "im khi nhắc backlog trên board" '[ -z "$o" ]'
o="$(run 'thẻ này còn thiếu acceptance criteria nào không' s12)"
ok "im khi hỏi acceptance criteria của thẻ" '[ -z "$o" ]'
o="$(run 'đọc file handover rồi làm tiếp bước hai' s13)"
ok "im khi đọc file handover" '[ -z "$o" ]'
o="$(run 'bước nghiệm thu của thẻ đã pass chưa' s14)"
ok "im khi hỏi bước nghiệm thu" '[ -z "$o" ]'
o="$(run 'mở bàn giao mới nhất ra xem' s15)"
ok "im khi mở bàn giao ra xem" '[ -z "$o" ]'
o="$(run 'đóng backlog item này và cập nhật ticket' s16)"
ok "im khi đóng backlog item và cập nhật ticket" '[ -z "$o" ]'
o="$(run 'giải thích đoạn code này giúp mình' s27)"
ok "im khi chỉ nhờ giải thích" '[ -z "$o" ]'
o="$(run 'nút này bị lỗi, fix bug giúp mình' s28)"
ok "im khi nhắc lỗi thông thường" '[ -z "$o" ]'

# Ý định rõ ràng vẫn gợi ý đúng skill (có dấu và không dấu)
o="$(run 'viết acceptance criteria cho tính năng đăng nhập' s17)"
ok "có dấu → ba-requirements" '[[ "$o" == *"/ba-requirements"* ]]'
o="$(run 'viet tieu chi chap nhan theo chuan ears' s18)"
ok "không dấu → ba-requirements" '[[ "$o" == *"/ba-requirements"* ]]'
o="$(run 'tôi sắp hết phiên rồi, viết bàn giao giúp tôi' s19)"
ok "có dấu → orca-handover" '[[ "$o" == *"/orca-handover"* ]]'
o="$(run 'viet handover de phien sau lam tiep nhe' s20)"
ok "không dấu → orca-handover" '[[ "$o" == *"/orca-handover"* ]]'
o="$(run 'chuẩn bị uat và viết kịch bản uat cho đợt này' s21)"
ok "có dấu → ba-uat" '[[ "$o" == *"/ba-uat"* ]]'
o="$(run 'lap ke hoach uat va bien ban nghiem thu' s22)"
ok "không dấu → ba-uat" '[[ "$o" == *"/ba-uat"* ]]'
o="$(run 'tách backlog thành các việc nhỏ và viết user story' s23)"
ok "có dấu → to-tickets" '[[ "$o" == *"/to-tickets"* ]]'
o="$(run 'chia backlog thanh ticket cho sprint toi' s24)"
ok "không dấu → to-tickets" '[[ "$o" == *"/to-tickets"* ]]'
o="$(run 'kiểm tra lệch tài liệu trong docs và README giúp tôi' s25)"
ok "có dấu → doc-drift" '[[ "$o" == *"/doc-drift"* ]]'
o="$(run 'chay doc drift xem tai lieu con khop code khong' s26)"
ok "không dấu → doc-drift" '[[ "$o" == *"/doc-drift"* ]]'
o="$(run 'giải thích từng bước cách OAuth chạy' s29)"
ok "có dấu → teach-me" '[[ "$o" == *"/teach-me"* ]]'
o="$(run 'loi tai dien o API nay, debug ky giup toi' s30)"
ok "không dấu → orca-issue" '[[ "$o" == *"/orca-issue"* ]]'

ok "log không chứa nội dung prompt" '! grep -q "tính năng" "$HOME/.claude/skill-hint.log" && [ -s "$HOME/.claude/skill-hint.log" ]'
ok "mọi skill trong hints có thật" 'python3 - <<PY
import json,sys
from pathlib import Path
h=json.load(open("profiles/default/skill-hints.json"))
spec=json.load(open("profiles/default/skills.json"))
known={p.name for p in Path("skills").iterdir() if (p/"SKILL.md").is_file()}|set(spec["private"])|set(spec["external"])
bad=[k for k in h if not k.startswith("_") and k not in known]
sys.exit(1 if bad else 0)
PY'
echo; echo "TỔNG: $((PASS+FAIL)) test · $PASS PASS · $FAIL FAIL"
[ "$FAIL" -eq 0 ]
