#!/usr/bin/env bash
# Test skills/ba-process-map/scripts/flow_lint.py: sơ đồ đúng không có lỗi; mỗi lỗi cấu trúc cài sẵn đều bị bắt.
set -uo pipefail
cd "$(dirname "$0")"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/flow-test.XXXXXX")"; trap 'rm -rf "$TMP"' EXIT
PASS=0; FAIL=0
ok(){ if eval "$2"; then PASS=$((PASS+1)); echo "  ok  $1"; else FAIL=$((FAIL+1)); echo "  NO  $1"; fi; }
S=skills/ba-process-map/scripts/flow_lint.py
lint(){ python3 -I "$S" "$1" 2>&1; }
cat > "$TMP/good.md" <<'M'
# Hoàn tiền
```mermaid
flowchart TD
  subgraph Khách
    S([Bắt đầu]) --> A[Gửi yêu cầu hoàn tiền]
  end
  subgraph Hệ thống
    A --> B{Còn trong 7 ngày?}
    B -->|Có| C[Tạo yêu cầu chờ xử lý]
    B -->|Không| D[Từ chối và nêu lý do]
  end
  subgraph Vận hành
    C --> E{Trên 5 triệu?}
    E -- Có --> F[Quản lý duyệt]
    E -- Không --> G[Duyệt tự động]
    F --> H([Kết thúc])
    G --> H
  end
  D --> H
```
M
o="$(lint "$TMP/good.md")"; rc=$?
ok "sơ đồ đúng: rc 0, 0 lỗi" '[ "$rc" -eq 0 ] && [[ "$o" == *"0 lỗi"* ]]'
mk(){ printf '```mermaid\nflowchart TD\n%s\n```\n' "$2" > "$TMP/$1.md"; }
mk nostart "A[a] --> B[b]
B --> A"
o="$(lint "$TMP/nostart.md")"; ok "không có điểm bắt đầu" '[[ "$o" == *"no_start"* ]]'
mk twostarts "S1([Bắt đầu]) --> A[a]
S2([Bắt đầu khác]) --> A
A --> E([Kết thúc])"
o="$(lint "$TMP/twostarts.md")"; ok "nhiều điểm bắt đầu" '[[ "$o" == *"many_starts"* ]]'
mk noend "S([Bắt đầu]) --> A[a]
A --> B[b]
B --> A"
o="$(lint "$TMP/noend.md")"; ok "không có điểm kết thúc" '[[ "$o" == *"no_end"* ]]'
mk deadend "S([Bắt đầu]) --> A[a]
A --> B[b]
A --> E([Kết thúc])"
o="$(lint "$TMP/deadend.md")"; ok "việc cụt không phải điểm kết thúc" '[[ "$o" == *"dead_end"* && "$o" == *"B"* ]]'
mk onebranch "S([Bắt đầu]) --> D{Hợp lệ?}
D -->|Có| E([Kết thúc])"
o="$(lint "$TMP/onebranch.md")"; ok "điều kiện chỉ có một nhánh" '[[ "$o" == *"decision_branches"* ]]'
mk nolabel "S([Bắt đầu]) --> D{Hợp lệ?}
D --> A[a]
D -->|Không| B[b]
A --> E([Kết thúc])
B --> E"
o="$(lint "$TMP/nolabel.md")"; ok "nhánh của điều kiện thiếu nhãn" '[[ "$o" == *"unlabeled_branch"* ]]'
mk unreach "S([Bắt đầu]) --> A[a]
A --> E([Kết thúc])
X[mồ côi] --> Y[y]
Y --> X"
o="$(lint "$TMP/unreach.md")"; ok "nút không tới được từ điểm bắt đầu" '[[ "$o" == *"unreachable"* ]]'
mk nolane "S([Bắt đầu]) --> A[a]
A --> E([Kết thúc])"
o="$(lint "$TMP/nolane.md")"; rc=$?; ok "không chia làn: chỉ cảnh báo, rc 0" '[[ "$o" == *"no_lanes"* ]] && [ "$rc" -eq 0 ]'
printf 'chỉ là văn bản, không có sơ đồ\n' > "$TMP/none.md"; o="$(lint "$TMP/none.md")"; ok "tệp không có sơ đồ: lỗi empty" '[[ "$o" == *"empty"* ]]'
lint "$TMP/khong-co.md" >/dev/null; ok "tệp không tồn tại: rc khác 0" '[ $? -ne 0 ]'
ok "json hợp lệ" 'python3 -I "$S" "$TMP/good.md" --format json | python3 -c "import json,sys;json.load(sys.stdin)"'
ok "tất định" '[ "$(lint "$TMP/good.md")" = "$(lint "$TMP/good.md")" ]'
echo; echo "TỔNG: $((PASS+FAIL)) test · $PASS PASS · $FAIL FAIL"
[ "$FAIL" -eq 0 ]
