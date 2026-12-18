#!/usr/bin/env bash
# test-usage.sh — test thanh usage (bin/usage/): lõi, vỏ Claude, vỏ Codex (MCP), installer.
# Mọi thứ chạy trong HOME/CODEX_HOME tạm, không đụng cấu hình thật của máy.
set -uo pipefail
cd "$(dirname "$0")"
SRC="$(pwd)"
T=0; P=0; F=0
assert(){ local want="$1" desc="$2" got="$3"; T=$((T+1))
  if [ "$got" = "$want" ]; then P=$((P+1)); printf '  \033[1;32mok\033[0m  %s\n' "$desc"
  else F=$((F+1)); printf '  \033[1;31mNO\033[0m  %s \033[2m(want %s got %s)\033[0m\n' "$desc" "$want" "$got"; fi; }
has(){ grep -qF -- "$2" <<<"$1" && echo 1 || echo 0; }
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
U="$SRC/bin/usage"
export HOME="$TMP/home" CODEX_HOME="$TMP/home/.codex" AGENT_USAGE_STATE_DIR="$TMP/state"
mkdir -p "$HOME" "$AGENT_USAGE_STATE_DIR"

echo "── A. lõi ──"
out=$(python3 - "$U" <<'PY'
import sys; sys.path.insert(0, sys.argv[1]); import core
r = core.load_rates()
print(core.compact(999), core.compact(1500), core.compact(2_500_000))
print("%.6f" % core.request_cost(r, "gpt-6.2-sol", 200_000, 0, 0, 0))
print("%.6f" % core.request_cost(r, "gpt-6.2-sol", 300_000, 0, 0, 0))
print(core.request_cost(r, "khong-co", 10, 0, 0, 0))
print(core.cost_label(0.5, 0), "|", core.cost_label(0, 2), "|", core.cost_label(0.5, 1))
print(core.render("M", 12.4, None, 0, 0, None))
PY
)
assert 1 "compact 999 / 1.5k / 2.5M" "$(has "$out" "999 1.5k 2.5M")"
assert 1 "giá 200k input gpt-6.2-sol = \$0.4 (dưới ngưỡng 272k)" "$(has "$out" "0.400000")"
assert 1 "vượt 272k → input x2 (300k = \$1.2)" "$(has "$out" "1.200000")"
assert 1 "model chưa có giá → None" "$(has "$out" "None")"
assert 1 "nhãn chi phí: có giá / chưa giá / lẫn" "$(has "$out" '$0.5000 | chưa có giá | $0.5000 + ? (1 req chưa có giá)')"
assert 1 "chưa có lượt → 'lượt: chờ dữ liệu'" "$(has "$out" "M · ctx 12% · lượt: chờ dữ liệu")"

echo "── B. vỏ Claude ──"
CL="python3 $U/claude.py"
pl(){ printf '{"session_id":"s1","model":{"display_name":"Opus"},"cost":{"total_cost_usd":%s},"context_window":{"used_percentage":40,"current_usage":{"input_tokens":%s,"cache_creation_input_tokens":%s,"cache_read_input_tokens":%s,"output_tokens":%s}}}' "$@"; }
out=$(pl 0.10 1000 2000 7000 300 | $CL)
assert 2 "in đúng 2 dòng" "$(printf '%s\n' "$out" | wc -l | tr -d ' ')"
assert 1 "dòng 1: model · ctx · lượt · + · tổng" "$(has "$out" "Opus · ctx 40% · lượt: 10.0k in / 300 out · + \$0.1000 · tổng \$0.1000")"
assert 1 "dòng 2: cache + phiên" "$(has "$out" "cache: read 7.0k · write 2.0k · new 1.0k · hit 70% · 1 req | phiên: 1 req, 70% từ cache")"
out=$(pl 0.25 500 0 9500 100 | $CL)
assert 1 "request 2: delta chi phí = 0.15" "$(has "$out" "+ \$0.1500 · tổng \$0.2500")"
assert 1 "phiên cộng dồn 2 req" "$(has "$out" "phiên: 2 req, 82% từ cache")"
out=$(pl 0.25 500 0 9500 100 | $CL)
assert 1 "payload lặp lại không đếm thêm request" "$(has "$out" "phiên: 2 req")"
assert "usage: –" "payload hỏng → 'usage: –'" "$(echo 'not json' | $CL)"
assert "usage: –" "thiếu current_usage → 'usage: –'" "$(echo '{"session_id":"s2"}' | $CL)"
echo 'not json' | $CL >/dev/null 2>&1;                               assert 0 "payload hỏng vẫn exit 0" $?
mkdir -p "$HOME/.orca/agent-hooks"; printf '#!/bin/sh\ncat > "%s/orca-got"\n' "$TMP" > "$HOME/.orca/agent-hooks/claude-statusline.sh"
chmod +x "$HOME/.orca/agent-hooks/claude-statusline.sh"
pl 0.30 1 0 0 1 | $CL >/dev/null
assert 1 "chuyển payload cho hook Orca" "$(has "$(cat "$TMP/orca-got" 2>/dev/null)" '"session_id":"s1"')"

echo "── B2. vỏ Antigravity ──"
AG="python3 $U/antigravity.py"
apl(){ printf '{"session_id":"ag1","model":{"display_name":"Gemini 3.8 Flash"},"cost":{"total_cost_usd":%s},"context_window":{"used_percentage":25,"current_usage":{"input_tokens":%s,"cache_creation_input_tokens":%s,"cache_read_input_tokens":%s,"output_tokens":%s}}}' "$@"; }
out=$(apl 0.05 1000 2000 7000 300 | $AG)
assert 2 "in đúng 2 dòng (Antigravity)" "$(printf '%s\n' "$out" | wc -l | tr -d ' ')"
assert 1 "dòng 1: model · ctx · lượt · + · tổng" "$(has "$out" "Gemini 3.8 Flash · ctx 25% · lượt: 10.0k in / 300 out · + \$0.0500 · tổng \$0.0500")"
assert 1 "dòng 2: cache + phiên" "$(has "$out" "cache: read 7.0k · write 2.0k · new 1.0k · hit 70% · 1 req | phiên: 1 req, 70% từ cache")"
out=$(apl 0.12 500 0 9500 100 | $AG)
assert 1 "request 2: delta chi phí = 0.07" "$(has "$out" "+ \$0.0700 · tổng \$0.1200")"
assert 1 "phiên cộng dồn 2 req" "$(has "$out" "phiên: 2 req, 82% từ cache")"
assert 1 "payload rỗng/hỏng → fallback lịch sự" "$(has "$(echo 'not json' | $AG)" "Gemini · lượt: chờ dữ liệu")"
echo 'not json' | $AG >/dev/null 2>&1;                               assert 0 "payload hỏng vẫn exit 0" $?
printf '#!/bin/sh\ncat > "%s/orca-ag-got"\n' "$TMP" > "$HOME/.orca/agent-hooks/antigravity-statusline.sh"
chmod +x "$HOME/.orca/agent-hooks/antigravity-statusline.sh"
apl 0.15 1 0 0 1 | $AG >/dev/null
assert 1 "chuyển payload cho hook Orca Antigravity" "$(has "$(cat "$TMP/orca-ag-got" 2>/dev/null)" '"session_id":"ag1"')"

echo "── C. vỏ Codex (MCP) ──"
TID="11111111-2222-3333-4444-555555555555"
mkdir -p "$CODEX_HOME/sessions/2026/11/27"
LOGF="$CODEX_HOME/sessions/2026/11/27/rollout-2026-11-27T10-00-00-$TID.jsonl"
{
  echo '{"type":"turn_context","payload":{"turn_id":"t1","model":"gpt-6.2-sol"}}'
  echo '{"type":"event_msg","payload":{"type":"task_started","turn_id":"t1"}}'
  echo "{\"type\":\"token_usage_record\",\"payload\":{\"turn_id\":\"t1\",\"thread_id\":\"$TID\",\"response_id\":\"r1\",\"usage\":{\"input_tokens\":100000,\"cached_input_tokens\":80000,\"cache_write_input_tokens\":0,\"output_tokens\":1000}}}"
  echo "{\"type\":\"token_usage_record\",\"payload\":{\"turn_id\":\"t1\",\"thread_id\":\"$TID\",\"response_id\":\"r1\",\"usage\":{\"input_tokens\":100000,\"cached_input_tokens\":80000,\"cache_write_input_tokens\":0,\"output_tokens\":1000}}}"
} > "$LOGF"
mcp(){ python3 "$U/codex_mcp.py"; }
req(){ printf '%s\n' "$@" | mcp; }
READ="{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"resources/read\",\"params\":{\"uri\":\"ui://agent-usage/footer\",\"_meta\":{\"com.openai/codex-statusline-state\":{\"thread\":{\"id\":\"$TID\",\"model\":{\"display_name\":\"GPT-6.2-Sol\",\"reasoning_level\":\"medium\"},\"usage\":{\"context\":{\"used_percentage\":4}}}}}}}"
out=$(req '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' '{"jsonrpc":"2.0","method":"notifications/initialized"}' '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' "$READ")
assert 3 "3 reply (notification không trả lời)" "$(printf '%s\n' "$out" | wc -l | tr -d ' ')"
assert 1 "tools/list có statusline entrypoint" "$(has "$out" '"type": "statusline"')"
text=$(printf '%s\n' "$out" | tail -1 | python3 -c 'import sys,json;print(json.loads(json.load(sys.stdin)["result"]["contents"][0]["text"]))')
# 20k new*$2 + 80k read*$0.10 + 1k out*$10 = 0.04+0.008+0.01 = $0.058; response trùng r1 chỉ tính 1 lần
assert 1 "Codex turn splits cached and uncached input" "$(has "$text" "GPT-6.2-Sol medium · ctx 4% · 1 req · 20.0k uncached in · 80.0k cached in · 1.0k out")"
assert 1 "Codex total and scoped API estimates" "$(has "$text" "100.0k total in · 80% hit · API est. \$0.0580 turn · \$0.0580 thread (1 req)")"
echo "{\"type\":\"token_usage_record\",\"payload\":{\"turn_id\":\"t1\",\"thread_id\":\"$TID\",\"response_id\":\"r2\",\"usage\":{\"input_tokens\":1000,\"cached_input_tokens\":500,\"cache_write_input_tokens\":200,\"output_tokens\":10}}}" >> "$LOGF"
text=$(req "$READ" | python3 -c 'import sys,json;print(json.loads(json.load(sys.stdin)["result"]["contents"][0]["text"]))')
assert 1 "Cache writes belong to uncached input" "$(has "$text" "2 req · 20.5k uncached in · 80.5k cached in")"
assert 1 "Cache writes priced once" "$(has "$text" "200 cache write · API est. \$0.0593 turn")"
BAD="{\"jsonrpc\":\"2.0\",\"id\":4,\"method\":\"resources/read\",\"params\":{\"uri\":\"ui://agent-usage/footer\",\"_meta\":{\"com.openai/codex-statusline-state\":{\"thread\":{\"id\":\"khong-phai-uuid\"}}}}}"
text=$(req "$BAD" | python3 -c 'import sys,json;print(json.loads(json.load(sys.stdin)["result"]["contents"][0]["text"]))')
assert "Codex · lượt: chờ dữ liệu" "thread lạ → chờ dữ liệu" "$text"
out=$(req '{"jsonrpc":"2.0","id":5,"method":"khong/co"}' 'rac')
assert 1 "method lạ → -32601" "$(has "$out" '-32601')"
assert 1 "dòng rác → -32700" "$(has "$out" '-32700')"

echo "── D. installer ──"
I="python3 $U/install.py"
mkdir -p "$HOME/.claude" "$CODEX_HOME" "$HOME/.gemini/antigravity-cli" \
  "$HOME/.gemini-profiles/worker2/.gemini/antigravity-cli" \
  "$HOME/.gemini-profiles/worker3/.gemini/antigravity-cli" \
  "$HOME/.gemini-profiles/agy-extra/.gemini/antigravity-cli"
echo '{"model":"x","statusLine":{"type":"command","command":"/old/line.sh"}}' > "$HOME/.claude/settings.json"
echo '{"model":"Gemini 3.8 Flash","statusLine":{"type":"command","command":"/old/agy.sh"}}' > "$HOME/.gemini/antigravity-cli/settings.json"
echo '{"model":"Gemini 3.8 Flash","statusLine":{"type":"command","command":"/old/w2.sh"}}' > "$HOME/.gemini-profiles/worker2/.gemini/antigravity-cli/settings.json"
echo '{"model":"Gemini 3.8 Flash"}' > "$HOME/.gemini-profiles/worker3/.gemini/antigravity-cli/settings.json"
cat > "$CODEX_HOME/config.toml" <<'TOML'
model = "gpt-6.2-sol"

[tui]
status_line_provider = { server = "cache-statusline", tool = "statusline" }
status_line = ["model-with-reasoning", "context-used"]

[tui.model_availability_nux]
"gpt-6.1-sol" = 4
TOML
cp "$CODEX_HOME/config.toml" "$TMP/codex-orig.toml"
out=$($I install 2>&1);                                               assert 0 "install (không --replace) exit 0" $?
assert 1 "giữ statusLine Claude có sẵn" "$(has "$out" "GIỮ NGUYÊN; chạy lại với --replace")"
assert 1 "giữ statusLine Antigravity có sẵn" "$(has "$out" "Antigravity: đã có statusLine khác")"
assert 1 "giữ statusLine Antigravity (worker2) có sẵn" "$(has "$out" "Antigravity (worker2): đã có statusLine khác")"
assert "/old/line.sh" "settings.json không bị đổi" "$(python3 -c 'import json,os;print(json.load(open(os.environ["HOME"]+"/.claude/settings.json"))["statusLine"]["command"])')"
assert "/old/agy.sh" "Antigravity settings.json không bị đổi" "$(python3 -c 'import json,os;print(json.load(open(os.environ["HOME"]+"/.gemini/antigravity-cli/settings.json"))["statusLine"]["command"])')"
assert "/old/w2.sh" "worker2 settings.json không bị đổi khi thiếu --replace" "$(python3 -c 'import json,os;print(json.load(open(os.environ["HOME"]+"/.gemini-profiles/worker2/.gemini/antigravity-cli/settings.json"))["statusLine"]["command"])')"
assert 1 "worker3 chưa có statusLine → được cài ngay" "$(has "$(cat "$HOME/.gemini-profiles/worker3/.gemini/antigravity-cli/settings.json")" "/.agent-usage/antigravity.py")"
assert 1 "agy-extra (profile mới) → được cài ngay" "$(has "$(cat "$HOME/.gemini-profiles/agy-extra/.gemini/antigravity-cli/settings.json")" "/.agent-usage/antigravity.py")"
cmp -s "$CODEX_HOME/config.toml" "$TMP/codex-orig.toml"; assert 0 "config.toml không bị đổi khi đã có provider khác" $?
assert 1 "đã chép 5 file vào ~/.agent-usage" "$(ls "$HOME/.agent-usage" | grep -c -e core.py -e claude.py -e codex_mcp.py -e antigravity.py -e rates.json | grep -q 5 && echo 1 || echo 0)"
out=$($I install --replace 2>&1);                                     assert 0 "install --replace exit 0" $?
assert 1 "Claude statusLine trỏ ~/.agent-usage/claude.py" "$(has "$(cat "$HOME/.claude/settings.json")" "/.agent-usage/claude.py")"
assert 1 "Antigravity statusLine trỏ ~/.agent-usage/antigravity.py" "$(has "$(cat "$HOME/.gemini/antigravity-cli/settings.json")" "/.agent-usage/antigravity.py")"
assert 1 "worker2 statusLine trỏ ~/.agent-usage/antigravity.py sau --replace" "$(has "$(cat "$HOME/.gemini-profiles/worker2/.gemini/antigravity-cli/settings.json")" "/.agent-usage/antigravity.py")"
assert "x" "giữ các khoá khác của settings.json" "$(python3 -c 'import json,os;print(json.load(open(os.environ["HOME"]+"/.claude/settings.json"))["model"])')"
python3 -c 'import tomllib,os;tomllib.load(open(os.environ["CODEX_HOME"]+"/config.toml","rb"))'; assert 0 "config.toml sau cài vẫn đúng TOML" $?
v=$(python3 -c 'import tomllib,os;d=tomllib.load(open(os.environ["CODEX_HOME"]+"/config.toml","rb"));print(d["tui"]["status_line_provider"]["server"], "agent-usage" in d["mcp_servers"], d["tui"]["model_availability_nux"]["gpt-6.1-sol"], d["tui"]["status_line"][0])')
assert "agent-usage True 4 model-with-reasoning" "provider + mcp_servers đúng, bảng con và khoá khác còn nguyên" "$v"
cp "$CODEX_HOME/config.toml" "$TMP/after1.toml"; cp "$HOME/.claude/settings.json" "$TMP/after1.json"; cp "$HOME/.gemini/antigravity-cli/settings.json" "$TMP/after1.gemini.json"; cp "$HOME/.gemini-profiles/worker2/.gemini/antigravity-cli/settings.json" "$TMP/after1.w2.json"
$I install --replace >/dev/null 2>&1
cmp -s "$CODEX_HOME/config.toml" "$TMP/after1.toml" && cmp -s "$HOME/.claude/settings.json" "$TMP/after1.json" && cmp -s "$HOME/.gemini/antigravity-cli/settings.json" "$TMP/after1.gemini.json" && cmp -s "$HOME/.gemini-profiles/worker2/.gemini/antigravity-cli/settings.json" "$TMP/after1.w2.json"; assert 0 "cài lại lần 2 không đổi gì (idempotent)" $?
st="$($I status)"
assert 1 "status báo đã cài cả ba + profile phụ" "$(has "$st" "antigravity: agent-usage")"
assert 1 "status báo worker2 và worker3" "$( [ "$(has "$st" "antigravity (worker2): agent-usage")" = 1 ] && [ "$(has "$st" "antigravity (worker3): agent-usage")" = 1 ] && echo 1 || echo 0 )"
$I uninstall >/dev/null 2>&1;                                         assert 0 "uninstall exit 0" $?
assert "/old/line.sh" "uninstall trả lại statusLine Claude cũ" "$(python3 -c 'import json,os;print(json.load(open(os.environ["HOME"]+"/.claude/settings.json"))["statusLine"]["command"])')"
assert "/old/agy.sh" "uninstall trả lại statusLine Antigravity cũ" "$(python3 -c 'import json,os;print(json.load(open(os.environ["HOME"]+"/.gemini/antigravity-cli/settings.json"))["statusLine"]["command"])')"
assert "/old/w2.sh" "uninstall trả lại statusLine worker2 cũ" "$(python3 -c 'import json,os;print(json.load(open(os.environ["HOME"]+"/.gemini-profiles/worker2/.gemini/antigravity-cli/settings.json"))["statusLine"]["command"])')"
assert "None" "uninstall gỡ statusLine worker3" "$(python3 -c 'import json,os;print(json.load(open(os.environ["HOME"]+"/.gemini-profiles/worker3/.gemini/antigravity-cli/settings.json")).get("statusLine"))')"
assert "None" "uninstall gỡ statusLine agy-extra" "$(python3 -c 'import json,os;print(json.load(open(os.environ["HOME"]+"/.gemini-profiles/agy-extra/.gemini/antigravity-cli/settings.json")).get("statusLine"))')"
cmp -s "$CODEX_HOME/config.toml" "$TMP/codex-orig.toml"; assert 0 "uninstall trả config.toml về đúng bản gốc" $?
rm -rf "$HOME/.agent-usage" "$HOME/.claude/settings.json" "$HOME/.gemini/antigravity-cli/settings.json" "$HOME/.gemini-profiles"; : > "$CODEX_HOME/config.toml"
$I install >/dev/null 2>&1;                                           assert 0 "máy trống: install exit 0" $?
v=$(python3 -c 'import tomllib,os;d=tomllib.load(open(os.environ["CODEX_HOME"]+"/config.toml","rb"));print(d["tui"]["status_line_provider"]["server"])')
assert "agent-usage" "máy trống: tạo [tui] + provider" "$v"
assert 1 "máy trống: tạo statusLine Claude" "$(has "$(cat "$HOME/.claude/settings.json")" "/.agent-usage/claude.py")"
assert 1 "máy trống: tạo statusLine Antigravity" "$(has "$(cat "$HOME/.gemini/antigravity-cli/settings.json")" "/.agent-usage/antigravity.py")"
printf 'model = "x"\n[tui\n' > "$CODEX_HOME/config.toml"; cp "$CODEX_HOME/config.toml" "$TMP/broken.toml"
$I install --only codex >/dev/null 2>&1;                              assert 1 "config.toml hỏng sẵn → exit 1" $?
cmp -s "$CODEX_HOME/config.toml" "$TMP/broken.toml"; assert 0 "config.toml hỏng sẵn → không ghi đè" $?

# Hồi quy lỗi 5: settings của một profile Antigravity hỏng → cảnh báo, làm tiếp profile khác, vẫn save_prev, trả rc != 0 (cả install lẫn uninstall)
mkdir -p "$HOME/.gemini-profiles/worker-aaa-broken/.gemini/antigravity-cli" \
         "$HOME/.gemini-profiles/worker-zzz-good/.gemini/antigravity-cli"
printf '{broken-json\n' > "$HOME/.gemini-profiles/worker-aaa-broken/.gemini/antigravity-cli/settings.json"
echo '{"model":"Gemini 3.8 Flash","statusLine":{"type":"command","command":"/old/zzz.sh"}}' > "$HOME/.gemini-profiles/worker-zzz-good/.gemini/antigravity-cli/settings.json"
out_bi=$($I install --only antigravity --replace 2>&1); rc_bi=$?
assert 1 "install với 1 profile hỏng → trả rc 1" "$rc_bi"
assert 1 "install cảnh báo profile hỏng" "$(has "$out_bi" "CẢNH BÁO (Antigravity (worker-aaa-broken))")"
assert 1 "install vẫn cập nhật profile lành (worker-zzz-good)" "$(has "$(cat "$HOME/.gemini-profiles/worker-zzz-good/.gemini/antigravity-cli/settings.json")" "/.agent-usage/antigravity.py")"
assert "/old/zzz.sh" "install vẫn save_prev cho profile lành" "$(python3 -c 'import json,os;print(json.load(open(os.environ["HOME"]+"/.agent-usage/previous.json"))["antigravity_profile_statusLine:worker-zzz-good"]["command"])')"
out_bu=$($I uninstall --only antigravity 2>&1); rc_bu=$?
assert 1 "uninstall với 1 profile hỏng → trả rc 1" "$rc_bu"
assert 1 "uninstall cảnh báo profile hỏng" "$(has "$out_bu" "CẢNH BÁO (Antigravity (worker-aaa-broken))")"
assert "/old/zzz.sh" "uninstall vẫn trả lại statusLine cũ cho profile lành" "$(python3 -c 'import json,os;print(json.load(open(os.environ["HOME"]+"/.gemini-profiles/worker-zzz-good/.gemini/antigravity-cli/settings.json"))["statusLine"]["command"])')"
assert "False" "uninstall vẫn save_prev (đã pop key của profile lành)" "$(python3 -c 'import json,os;print("antigravity_profile_statusLine:worker-zzz-good" in json.load(open(os.environ["HOME"]+"/.agent-usage/previous.json")))')"

$I >/dev/null 2>&1;                                                   assert 1 "không lệnh → in hướng dẫn, exit 1" $?

echo; printf '\033[1mTỔNG: %d test · %d PASS · %d FAIL\033[0m\n' "$T" "$P" "$F"
[ "$F" -eq 0 ]
