#!/usr/bin/env bash
# test-telemetry.sh — test telemetry local (bin/usage/): giá, quét transcript Claude, khử trùng, báo cáo đa máy.
# Mọi thứ chạy trong HOME tạm với transcript giả, không đụng dữ liệu thật của máy.
set -uo pipefail
cd "$(dirname "$0")"
U="$(pwd)/bin/usage"
T=0; P=0; F=0
assert(){ local want="$1" desc="$2" got="$3"; T=$((T+1))
  if [ "$got" = "$want" ]; then P=$((P+1)); printf '  \033[1;32mok\033[0m  %s\n' "$desc"
  else F=$((F+1)); printf '  \033[1;31mNO\033[0m  %s \033[2m(want %s got %s)\033[0m\n' "$desc" "$want" "$got"; fi; }
has(){ grep -qF -- "$2" <<<"$1" && echo 1 || echo 0; }
TMP="$(mktemp -d)"; trap 'chmod -R u+w "$TMP"; rm -rf "$TMP"' EXIT
export HOME="$TMP/home" AGENT_TELEMETRY_HOST="may-1" PYTHONDONTWRITEBYTECODE=1
unset REAL_HOME AGENT_TELEMETRY_DIR CLAUDE_CONFIG_DIR AGENT_TELEMETRY_LOCAL_MODELS
TD="$HOME/.agent-telemetry"; PJ="$HOME/.claude/projects/p1"
mkdir -p "$PJ" "$HOME/code/demo/.git" "$HOME/code/demo/sub"
printf '[remote "origin"]\n\turl = https://user:SECRETTOKEN@example.com/org/demo-repo.git\n' > "$HOME/code/demo/.git/config"
ING="python3 $U/claude_ingest.py"; REP="python3 $U/report.py"
# q '<biểu thức Python trên E = danh sách sự kiện>'
q(){ python3 - "$TD" "$1" <<'PY'
import glob, json, sys
E = [json.loads(l) for f in sorted(glob.glob(sys.argv[1] + "/events/*/*.jsonl")) for l in open(f, encoding="utf-8") if l[:1] == "{"]
U = [e for e in E if e["kind"] == "turn_usage"]; C = [e for e in E if e["kind"] == "tool_call"]
u = {e["request_id"]: e for e in U}; c = {e["tool_use_id"]: e for e in C}
print(eval(sys.argv[2]))
PY
}

echo "── A. giá theo model ──"
out=$(python3 - "$U" <<'PY'
import sys; sys.path.insert(0, sys.argv[1]); import core
r = core.load_rates(); f = lambda *a, **k: "%.6f" % core.request_cost(r, *a, **k)
print("opus", f("claude-opus-5-6", 300_000, 0, 0, 0))
print("haiku-lo", f("claude-haiku-5-5", 100_000, 0, 0, 1000))
print("haiku-hi", f("claude-haiku-5-5", 200_000, 150_000, 0, 1000))
print("codex", f("gpt-6.2-sol", 300_000, 0, 0, 0))
print("cache", f("claude-sonnet-5-5", 18_135_494, 17_555_392, 579_326, 95_307, write_1h=579_326))
PY
)
assert 1 "Opus 300k input không bị phụ phí long-context (\$1.2)" "$(has "$out" "opus 1.200000")"
assert 1 "Haiku 5.5 đúng 100k: giá thấp" "$(has "$out" "haiku-lo 0.010500")"
assert 1 "Haiku 5.5 trên 100k (tính cả cache): giá cao" "$(has "$out" "haiku-hi 0.035000")"
assert 1 "Codex giữ ngưỡng 272k cũ" "$(has "$out" "codex 1.200000")"
assert 1 "cache 1h khớp chi phí Claude Code tự tính (5.027465)" "$(has "$out" "cache 5.027465")"

echo "── B. quét transcript ──"
python3 - "$HOME" "$PJ" <<'PY'
import json, os, sys
home, pj = sys.argv[1:]
cwd = home + "/code/demo/sub"
def usage(i=10, r=0, w5=0, w1=0, o=5, **k):
    return {"input_tokens": i, "cache_read_input_tokens": r, "cache_creation_input_tokens": w5 + w1, "output_tokens": o,
            "cache_creation": {"ephemeral_5m_input_tokens": w5, "ephemeral_1h_input_tokens": w1}, "speed": "standard", **k}
def asst(s, rid, ts, content=(), stop="end_turn", model="claude-opus-5-6", u=None, **k):
    return {"type": "assistant", "sessionId": s, "requestId": rid, "timestamp": ts, "cwd": cwd, "uuid": "u-" + str(rid) + ts,
            "message": {"id": "m-" + str(rid), "model": model, "stop_reason": stop, "content": list(content), "usage": u or usage()}, **k}
def use(i, n="Bash"): return {"type": "tool_use", "id": i, "name": n, "input": {"command": "echo LENH_BI_MAT"}}
def res(s, i, ts, err=False, text="OUTPUT_BI_MAT", tur=None, typ="user"):
    d = {"type": typ, "sessionId": s, "cwd": cwd, "message": {"content": [{"type": "tool_result", "tool_use_id": i, "is_error": err, "content": text}]}}
    if ts: d["timestamp"] = ts
    if tur is not None: d["toolUseResult"] = tur
    return d
def dump(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f: f.writelines(json.dumps(r) + "\n" for r in rows)
D = "2026-11-30T10:00:%02d.000Z"
s1 = [
    asst("s1", "r1", D % 1, [{"type": "text", "text": "LOI_DAP"}], u=usage(1000, 2000, 3000, 4000, 500)),
    asst("s1", "r1", D % 1, [use("t1")], u=usage(1000, 2000, 3000, 4000, 500)),
    res("s1", "t1", None, typ="api-request-blob"),
    res("s1", "t1", D % 4),
    asst("s1", "r2", D % 5, [use("t2"), use("t3", "WebFetch"), use("t4", "mcp__x__y"), use("t5", "Read")]),
    {"type": "call-started", "sessionId": "s1", "toolUseId": "t2", "timestamp": D % 7},
    res("s1", "t2", D % 9, True, "Exit code 127\nOUTPUT_BI_MAT", "Error: Exit code 127"),
    res("s1", "t3", D % 9, tur={"durationMs": 321}),
    res("s1", "t4", D % 9, True, "The user doesn't want to proceed"),
    res("s1", "t5", D % 9, True, "<tool_use_error>File không có</tool_use_error>"),
    asst("s1", None, D % 10, model="<synthetic>"),
    asst("s1", "r-fast", D % 11, u=usage(1_000_000, o=0, speed="fast")),
    asst("s1", "r-us", D % 12, u=usage(1_000_000, o=0, inference_geo="us")),
    asst("s1", "r-new", D % 13, model="claude-chua-co-gia-9"),
    asst("s1", "r-date", D % 14, model="claude-haiku-4-5-20251001", u=usage(1_000_000, o=0)),
    asst("s1", "r-local", D % 15, model="qwen-local"),
    asst("s1", "r-dec", "2026-12-01T00:00:00.000Z"),
]
dump(pj + "/s1.jsonl", s1)
with open(pj + "/s1.jsonl", "a") as f: f.write('{"type":"assistant", dong hong\n[]\n{"type":"assistant","message":{"usage":7}}\n')
# a0 đứng TRƯỚC s1 theo tên, và là bản fork chép lịch sử của s1
fork = [{"type": "derived-from", "sessionId": "a0", "sessions": []}] + [dict(r, sessionId="a0") for r in s1[:4]] + [asst("a0", "r-fork", D % 30)]
dump(pj + "/a0.jsonl", fork)
dump(pj + "/s1/subagents/agent-g1.jsonl", [asst("s1", "r-sub", D % 20, [use("t-sub")], agentId="g1", isSidechain=True), res("s1", "t-sub", D % 21)])
dump(pj + "/live.jsonl", [asst("live", "r-live", D % 40, stop=None, u=usage(o=1))])
PY
out=$(AGENT_TELEMETRY_LOCAL_MODELS="qwen" $ING 2>&1); assert 0 "quét lần đầu exit 0 (có dòng JSON hỏng)" $?
assert "1 1" "requestId lặp trong phiên và ở phiên fork → 1 bản ghi" "$(q 'sum(e["request_id"]=="r1" for e in U), sum(e["tool_use_id"]=="t1" for e in C)' | tr -d '(),')"
assert "s1 s1" "bản trùng gán về phiên gốc, không phải phiên fork" "$(q 'u["r1"]["session_id"]+" "+c["t1"]["session_id"]')"
assert "a0" "request mới của phiên fork vẫn được ghi" "$(q 'u["r-fork"]["session_id"]')"
assert "10000 1000 2000 3000 4000 500" "token tách đúng" "$(q '" ".join(str(u["r1"][k]) for k in ("tokens_in","input_new","cache_read","cache_write_5m","cache_write_1h","tokens_out"))')"
# 1000*4 + 2000*0.2 + 3000*5 + 4000*8 + 500*20 = 61400 / 1M
assert "0.0614 estimated" "chi phí từng request" "$(q '"%.4f %s" % (u["r1"]["cost_usd"], u["r1"]["cost_source"])')"
assert "8.0 4.4 1.0" "fast x2 · inference_geo us x1.1 · model có hậu tố ngày" "$(q '" ".join("%.1f" % u[k]["cost_usd"] for k in ("r-fast","r-us","r-date"))')"
assert "None unpriced" "model chưa có giá → null, unpriced" "$(q 'str(u["r-new"]["cost_usd"])+" "+u["r-new"]["cost_source"]')"
assert "local 0.0 local_zero" "model local → 0" "$(q '"%s %s %s" % (u["r-local"]["provider"], u["r-local"]["cost_usd"], u["r-local"]["cost_source"])')"
assert "0" "bỏ <synthetic>" "$(q 'sum(e["model"]=="<synthetic>" for e in U)')"
assert "g1 True s1 True" "subagent: agent_id, sidechain, phiên cha, tool" "$(q '"%s %s %s %s" % (u["r-sub"]["agent_id"], u["r-sub"]["is_sidechain"], u["r-sub"]["session_id"], "t-sub" in c)')"
assert "3000 timestamp_delta" "duration từ timestamp, bỏ qua api-request-blob" "$(q '"%s %s" % (c["t1"]["duration_ms"], c["t1"]["duration_source"])')"
assert "2000 call_started_delta" "duration từ call-started" "$(q '"%s %s" % (c["t2"]["duration_ms"], c["t2"]["duration_source"])')"
assert "321 tool_result" "duration từ toolUseResult.durationMs" "$(q '"%s %s" % (c["t3"]["duration_ms"], c["t3"]["duration_source"])')"
assert "False exit_nonzero 127" "tool lỗi: ok=false, exit_code" "$(q '"%s %s %s" % (c["t2"]["ok"], c["t2"]["error_kind"], c["t2"]["exit_code"])')"
assert "rejected tool_use_error" "phân loại lỗi khác" "$(q 'c["t4"]["error_kind"]+" "+c["t5"]["error_kind"]')"
assert "shell web mcp read" "chuẩn hoá tên tool" "$(q '" ".join(c[k]["tool_norm"] for k in ("t2","t3","t4","t5"))')"
assert "demo-repo" "tên repo từ origin, khi cwd là thư mục con" "$(q 'u["r1"]["repo"]')"
assert 0 "không lộ lệnh/output/lời đáp/token/HOME" "$(cat "$TD"/events/*/*.jsonl | grep -cE "BI_MAT|LOI_DAP|SECRETTOKEN|$HOME")"
assert "2026-11.jsonl 2026-12.jsonl" "chia file theo tháng của sự kiện" "$(ls "$TD/events/may-1" | tr '\n' ' ' | sed 's/ $//')"
assert "True" "mọi dòng có schema_version, event_id 24 hex" "$(q 'all(e["schema_version"]==1 and len(e["event_id"])==24 for e in E)')"

echo "── C. ghi dở, resume, quét lại ──"
assert "False" "request chưa có stop_reason, file còn mới → chưa ghi" "$(q '"r-live" in u')"
n=$(q 'len(E)')
$ING >/dev/null; assert "$n" "quét lần 2 thêm 0 dòng" "$(q 'len(E)')"
sed 's/"stop_reason": null/"stop_reason": "end_turn"/; s/"output_tokens": 1/"output_tokens": 77/' "$PJ/live.jsonl" >> "$PJ/live.jsonl.new"; cat "$PJ/live.jsonl.new" >> "$PJ/live.jsonl"; rm "$PJ/live.jsonl.new"
$ING >/dev/null; assert "77" "ghi xong ở lần quét sau → số cuối cùng" "$(q 'u["r-live"]["tokens_out"]')"
sed 's/r-live/r-treo/; s/"stop_reason": "end_turn"/"stop_reason": null/' "$PJ/live.jsonl" | head -1 > "$PJ/treo.jsonl"
$ING >/dev/null; assert "False" "request treo, file mới → chờ" "$(q '"r-treo" in u')"
touch -t 202601010000 "$PJ/treo.jsonl"
$ING >/dev/null; assert "True" "request treo, file cũ hơn 1 giờ → ghi" "$(q '"r-treo" in u')"
rm -rf "$TD/state"
sed -n 1p "$PJ/s1.jsonl" | sed 's/"r1"/"r-resume"/' >> "$PJ/s1.jsonl"
n=$(q 'len(E)'); $ING >/dev/null
assert "$((n+1)) 0.0614" "mất state rồi resume → thêm đúng 1 dòng, chi phí riêng request đó" "$(q '"%d %.4f" % (len(E), u["r-resume"]["cost_usd"])')"
$ING --full >/dev/null; assert "$((n+1))" "--full thêm 0 dòng" "$(q 'len(E)')"
ids=$(q 'sorted(e["event_id"] for e in E)'); mv "$TD/events" "$TMP/events-old"
AGENT_TELEMETRY_LOCAL_MODELS="qwen" $ING >/dev/null; assert "$ids" "mất events/ → tự dựng lại cùng event_id dù state còn" "$(q 'sorted(e["event_id"] for e in E)')"
printf '{"cut":' >> "$TD/events/may-1/2026-11.jsonl"
sed -n 1p "$PJ/s1.jsonl" | sed 's/"r1"/"r-sau-cut"/' >> "$PJ/s1.jsonl"; $ING >/dev/null
assert 1 "dòng cuối bị cụt → sự kiện mới nằm ở dòng riêng" "$(grep -c '^{.*r-sau-cut.*}$' "$TD/events/may-1/2026-11.jsonl")"
sed -i.bak '/^{"cut":$/d' "$TD/events/may-1/2026-11.jsonl"; rm "$TD/events/may-1/2026-11.jsonl.bak"

echo "── D. đa máy và báo cáo ──"
n=$(q 'len(E)')
AGENT_TELEMETRY_HOST=may-2 $ING --full >/dev/null
assert "$n" "transcript chép sang máy 2 không bị đếm lại" "$(q 'len(E)')"
mkdir -p "$TD/events/may-2"
head -1 "$TD/events/may-1/2026-11.jsonl" > "$TD/events/may-2/2026-11.jsonl"
echo '{"schema_version":1,"event_id":"l1","ts":"2026-11-30T11:00:00Z","kind":"turn_usage","host":"may-2","agent":"agy","session_id":"x","agent_id":null,"repo":"r2","provider":"local","model":"qwen","request_id":"l1","tokens_in":100,"input_new":100,"cache_read":0,"cache_write":0,"tokens_out":5,"cost_usd":0.0,"cost_source":"local_zero"}' >> "$TD/events/may-2/2026-11.jsonl"
echo 'rac' >> "$TD/events/may-2/2026-11.jsonl"
J(){ $REP --no-ingest --json "$@" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(eval(sys.argv[1]))' "$X"; }
X='d["total"]["requests"]'; all=$(J)
assert "$(q 'len({e["event_id"] for e in U})')" "report khử trùng giữa các máy, bỏ dòng rác" "$all"
X='d["by"]["host"]["may-2"]["requests"], d["by"]["provider"]["local"]["cost"]'; assert "(1, 0.0)" "tách theo host và provider" "$(J --host may-2)"
X='d["total"]["requests"]'; assert "1" "lọc --agent" "$(J --agent agy)"
assert "1" "lọc --repo" "$(J --repo r2)"
assert "1" "lọc --subagents only" "$(J --subagents only)"
assert "$((all-1))" "lọc --subagents none" "$(J --subagents none)"
assert "0" "lọc --since tương lai" "$(J --since 2099-01-01)"
X='d["tools"]["shell"]["errors"], sorted(d["tools"]["shell"]["duration"])'
assert "(1, ['call_started_delta', 'timestamp_delta'])" "độ trễ tách theo duration_source" "$(J)"
out=$($REP --no-ingest); assert 0 "report dạng bảng exit 0" $?
assert 1 "nhãn chi phí ước tính theo giá API" "$(has "$out" "ước tính theo giá API")"
assert 1 "nói rõ timestamp có thể gồm chờ cấp quyền" "$(has "$out" "chờ cấp quyền")"
$REP --since bay >/dev/null 2>&1; assert 2 "--since sai → exit 2" $?
cp "$U"/*.py "$U/rates.json" "$TMP/"; python3 - "$TMP/rates.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); d["models"]["claude-chua-co-gia-9"] = {"input": 1, "output": 1}; json.dump(d, open(sys.argv[1], "w"))
PY
X='d["total"]["unpriced"]'; assert "1" "model chưa giá được đếm riêng" "$(J)"
REP="python3 $TMP/report.py"; assert "0" "thêm giá sau → report tính lại bản ghi unpriced" "$(J)"
REP="python3 $U/report.py"

echo "── E. an toàn ──"
assert "$HOME/.agent-telemetry" "profile agy cô lập HOME → vẫn về gốc máy" "$(HOME="$HOME/.gemini-profiles/worker2" python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import telemetry; print(telemetry.base_dir())' "$U")"
assert "None" "cwd là HOME → repo null, không lộ tên user" "$(python3 -c 'import os, sys; sys.path.insert(0, sys.argv[1]); import telemetry; print(telemetry.repo_name(os.environ["HOME"]))' "$U")"
sed -n 1p "$PJ/s1.jsonl" | sed 's/"r1"/"r-khoa"/' >> "$PJ/s1.jsonl"
chmod -w "$TD/events/may-1" "$TD/events/may-1"/*.jsonl
out=$($ING 2>&1); assert 1 "không ghi được → exit 1, báo lỗi" $?
assert 0 "không ghi được → không traceback" "$(has "$out" Traceback)"
$REP >/dev/null 2>&1; assert 0 "không ghi được → report vẫn đọc dữ liệu cũ" $?
chmod u+w "$TD/events/may-1" "$TD/events/may-1"/*.jsonl
$ING >/dev/null; assert "True" "ghi lại được → bắt kịp, không mất request" "$(q '"r-khoa" in u')"
AGENT_TELEMETRY_DIR="$TMP/trong" $REP --no-ingest >/dev/null 2>&1; assert 0 "chưa có dữ liệu → exit 0" $?
AGENT_USAGE_HOME="$TMP/au" python3 "$U/install.py" install --only none >/dev/null
AGENT_TELEMETRY_DIR="$TMP/td3" python3 "$TMP/au/report.py" --json >/dev/null; assert 0 "bản cài ở ~/.agent-usage chạy được" $?

echo; printf '\033[1mTỔNG: %d test · %d PASS · %d FAIL\033[0m\n' "$T" "$P" "$F"
[ "$F" -eq 0 ]
