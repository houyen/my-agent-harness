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
unset REAL_HOME ANTIGRAVITY_HOME AGENT_TELEMETRY_DIR CLAUDE_CONFIG_DIR AGENT_TELEMETRY_LOCAL_MODELS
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

echo "── F. Antigravity (agy) ──"
export HOME="$TMP/home-agy"; TD="$HOME/.agent-telemetry"
AG="$HOME/.gemini/antigravity-cli"; AG2="$HOME/.gemini-profiles/worker2/.gemini/antigravity-cli"
mkdir -p "$HOME/code/demo/.git" "$AG/conversations" "$AG2/conversations"
printf '[remote "origin"]\n\turl = git@example.com:org/demo-repo.git\n' > "$HOME/code/demo/.git/config"
AING="python3 $U/agy_ingest.py"
cat > "$TMP/mkagy.py" <<'PY'
"""Tạo DB agy giả: mã hoá protobuf wire-format đúng số trường đã đo trên agy 1.6.2."""
import os, sqlite3, sys
T0 = 1796083200  # 2026-12-01T00:00:00Z
def vi(n):
    out = b""
    while True:
        n, b = n >> 7, n & 127
        out += bytes([b | (128 if n else 0)])
        if not n: return out
def pb(*fields):
    out = b""
    for k, v in fields:
        if v is None: continue
        if isinstance(v, int): out += vi(k << 3) + vi(v)
        else:
            v = v.encode() if isinstance(v, str) else v
            out += vi(k << 3 | 2) + vi(len(v)) + v
    return out
def ts(t): return pb((1, int(t)), (2, int(round(t % 1 * 1e9)) or None))
def usage(rid, i, c, o): return pb((2, i), (5, c or None), (3, o), (11, rid))
def gm(rid, model, i, c, o, **m):
    kv = [(20, pb((1, k), (2, v))) for k, v in m.items()]
    return pb((1, pb((4, usage(rid, i, c, o)), (19, model), *kv)))
def req(rid, i, c, o, t=T0, st=3): return (15, st, pb((1, ts(t)), (8, ts(t + 1)), (9, usage(rid, i, c, o)), (11, 77)), None, pb((20, "LOI_DAP")))
def tool(name, cid, uid, st=3, seq=((1, 0), (2, 1), (3, 3)), code=None, fmt="RunCommand", text="", err=None, typ=132, org=("tr", 0), t=T0):
    md = pb((1, ts(t)), (4, pb((1, cid), (2, name), (3, '{"c":"LENH_BI_MAT"}'))), (8, ts(t + seq[-1][1]) if seq else None),
            (20, pb((1, org[0]), (2, org[1]))), (26, pb(*[(1, pb((1, a), (2, ts(t + b)))) for a, b in seq]) if seq else None),
            (32, ts(t + 1)), (35, uid))
    if typ == 21: pl = pb((28, pb((6, code), (12, "OUTPUT_BI_MAT"))))
    else:
        a = pb((1, "type.googleapis.com/exa.cortex.core.tools." + fmt if fmt == "RunCommand" else "type.googleapis.com/gemini_coder.Step"), (2, pb((1, code or None)) if fmt == "RunCommand" else b""))
        pl = pb((140, pb((2, pb((1, text + "\nOUTPUT_BI_MAT"), (6, a if fmt else None))))))
    return (typ, st, md, pb((2, err)) if err else None, pl)
def db(path, gms, steps, home, fork=False, wal=False):
    if os.path.exists(path): os.remove(path)
    c = sqlite3.connect(path)
    if wal: c.execute("pragma journal_mode=wal"); c.execute("pragma wal_autocheckpoint=0")
    c.executescript("""create table trajectory_meta(trajectory_id text primary key, cascade_id text, trajectory_type int, source int);
      create table steps(idx integer primary key, step_type int, status int, has_subtrajectory numeric, metadata blob, error_details blob, permissions blob, task_details blob, render_info blob, step_payload blob, step_format int);
      create table gen_metadata(idx integer primary key, data blob, size int);
      create table trajectory_metadata_blob(id text primary key, data blob);
      create table parent_references(idx integer primary key, data blob);""")
    cid = os.path.basename(path)[:-3]
    c.execute("insert into trajectory_meta values(?,?,1,1)", ("tr-" + cid, cid))
    c.execute("insert into trajectory_metadata_blob values('x',?)", (pb((7, "file://" + home + "/code/demo")),))
    if fork: c.execute("insert into parent_references values(0,?)", (pb((1, "tr")),))
    c.executemany("insert into gen_metadata values(?,?,0)", enumerate(gms))
    c.executemany("insert into steps(idx,step_type,status,metadata,error_details,step_payload) values(?,?,?,?,?,?)", [(i, *s) for i, s in enumerate(steps)])
    c.commit()
    return c
PY
python3 - "$TMP" "$HOME" "$AG" "$AG2" <<'PY'
import sqlite3, sys
tmp, home, ag, ag2 = sys.argv[1:]; sys.path.insert(0, tmp)
from mkagy import *
C = ag + "/conversations/"
g1, s1 = gm("r1", "gemini-4-neon", 1000, 2000, 100), req("r1", 1000, 2000, 100)
t1 = tool("run_command", "call_11111", "uid1", text="Command exited with code 0.", org=("tr", 1))
main = [s1, t1,
  tool("run_command", "call_2", "uid2", code=3, text="Command exited with code 3."),
  tool("run_command", "call_3", "uid3", fmt="Step", text="x\nThe command exited with code 1."),
  tool("run_command", "call_4", "uid4", fmt=None, text="khong ro"),
  tool("read_file", "call_5", "uid5", st=7, seq=((1, 0), (2, 1), (7, 2)), err="file does not exist: DUONG_DAN_BI_MAT"),
  tool("edit_file", "call_6", "uid6", st=7, seq=((1, 0), (7, 2)), err="Permission denied for edit"),
  tool("run_command", "call_7", "uid7", st=6, seq=((1, 0), (2, 1), (6, 2)), code=2**64 - 1),
  tool("write_file", "call_8", "uid8", seq=((1, 0), (2, 1), (9, 2), (2, 60), (3, 60.5))),
  tool("grep_search", "call_11111", "uid9"),
  tool("run_command", "call_10", None, typ=21, code=2, seq=(), org=("old", 7)),
  tool("search_web", "call_12", "uid12", st=2, seq=((1, 0), (2, 1))),
  req("r-neg", 5, 0, 1, st=7), req("r-live", 1, 0, 1, st=2),
  req("r-38", 1_000_000, 0, 0), req("r-38b", 1_000_000, 0, 0, t=1798848000),
  req("r-cl", 1_000_000, 0, 0), req("r-un", 9, 0, 9), req("r-nogm", 1_000_000, 0, 0), req("r-big", 400_000, 0, 0)]
gms = [g1, gm("r-neg", "gemini-4-neon", 5, 0, 1), gm("r-38", "gemini-3.8-flash-n", 1, 0, 0), gm("r-38b", "gemini-3.8-flash-tiered", 1, 0, 0),
       gm("r-cl", "claude-sonnet-5-5-medium", 1, 0, 0), gm("r-un", "gemini-default", 9, 0, 9), gm("r-big", "gemini-4-hydrogen", 1, 0, 0), pb((1, pb((19, "x"))))]
db(C + "main.db", gms, main, home)
db(C + "aaa-fork.db", [g1, gm("r-fk", "gemini-4-neon", 1, 0, 1)], [s1, t1, req("r-fk", 1, 0, 1)], home, fork=True)
db(C + "sub1.db", [gm("r-s1", "gemini-4-neon", 1, 0, 1, parent_cascade_id="main", root_cascade_id="main")], [req("r-s1", 1, 0, 1)], home)
db(C + "sub2.db", [gm("r-s2", "gemini-4-neon", 1, 0, 1)], [req("r-s2", 1, 0, 1)], home)
c = sqlite3.connect(ag + "/conversation_summaries.db"); c.execute("create table conversation_summaries(conversation_id text, parent_conversation_id text)")
c.executemany("insert into conversation_summaries values(?,?)", [("sub2", "main"), ("main", "")]); c.commit()
db(ag2 + "/conversations/w2.db", [gm("r-w2", "gemini-4-neon", 1, 0, 1)], [req("r-w2", 1, 0, 1)], home)
PY
sum0=$(cat "$AG"/conversations/*.db "$AG2"/conversations/*.db | shasum)
out=$($AING 2>&1); assert 0 "agy: quét exit 0" $?
assert "" "agy: dữ liệu lành → không cảnh báo" "$(grep "CẢNH BÁO" <<<"$out")"
assert "agy google gemini-4-neon 3000 1000 2000 100 0.0048 estimated" "agy: token, model, chi phí" "$(q '" ".join(str(u["r1"][k]) for k in ("agent","provider","model","tokens_in","input_new","cache_read","tokens_out","cost_usd","cost_source"))')"
assert "2026-12-01T00:00:00.000Z demo-repo default main None" "agy: thời điểm, repo, profile, phiên" "$(q '" ".join(str(u["r1"][k]) for k in ("ts","repo","profile","session_id","agent_id"))')"
assert "1 1 aaa-fork" "agy: phiên /fork không đếm lại, giữ phiên gốc" "$(q '"%d %d %s" % (sum(e["request_id"]=="r1" for e in U), sum(e["tool_use_id"]=="call_11111" and e["tool_raw"]=="run_command" for e in C), u["r-fk"]["session_id"])')"
assert "main sub1 True main sub2 True" "agy: subagent qua gen_metadata và qua conversation_summaries" "$(q '" ".join(str(u[r][k]) for r in ("r-s1","r-s2") for k in ("session_id","agent_id","is_sidechain"))')"
assert "worker2" "agy: profile phụ" "$(q 'u["r-w2"]["profile"]')"
assert "2" "agy: hai tool trùng call_id vẫn là hai sự kiện" "$(q 'sum(e["tool_use_id"]=="call_11111" for e in C)')"
r(){ q "' '.join(str(c['$1'][k]) for k in ('ok','error_kind','exit_code'))"; }
assert "False exit_nonzero 3" "agy: exit code có cấu trúc dù status DONE" "$(r call_2)"
assert "False exit_nonzero 1" "agy: định dạng gemini_coder.Step → đọc từ dòng thông báo" "$(r call_3)"
assert "None None None" "agy: không rõ exit code → null, không coi là thành công" "$(r call_4)"
assert "False tool_error None" "agy: tool lỗi" "$(r call_5)"
assert "False permission_denied None" "agy: bị từ chối quyền" "$(r call_6)"
assert "False interrupted -1" "agy: bị huỷ, exit code âm" "$(r call_7)"
assert "False exit_nonzero 2" "agy: bước kiểu cũ (type 21), không có step UUID" "$(r call_10)"
assert "500 call_started_delta" "agy: thời lượng không gồm lúc chờ cấp quyền" "$(q '"%s %s" % (c["call_8"]["duration_ms"], c["call_8"]["duration_source"])')"
assert "shell read edit write search" "agy: chuẩn hoá tên tool" "$(q '" ".join({e["tool_raw"]: e["tool_norm"] for e in C}[k] for k in ("run_command","read_file","edit_file","write_file","grep_search"))')"
assert "False False True" "agy: đang chạy thì chờ; request lỗi có token vẫn ghi" "$(q '"%s %s %s" % ("r-live" in u, "call_12" in c, "r-neg" in u)')"
assert "0.75 1.5" "agy: giá 3.8 Flash đổi theo ngày của request" "$(q '"%s %s" % (u["r-38"]["cost_usd"], u["r-38b"]["cost_usd"])')"
assert "0.6" "agy: Gemini 4 không bị phụ phí 272k của Codex" "$(q 'u["r-big"]["cost_usd"]')"
assert "anthropic 2.0" "agy: model Claude chạy qua agy" "$(q '"%s %s" % (u["r-cl"]["provider"], u["r-cl"]["cost_usd"])')"
assert "None unpriced None unpriced" "agy: model lạ hoặc thiếu tên → unpriced" "$(q '" ".join(str(u[r][k]) for r in ("r-un","r-nogm") for k in ("cost_usd","cost_source"))')"
assert 0 "agy: không lộ lệnh/output/lời đáp/lỗi/HOME" "$(cat "$TD"/events/*/*.jsonl | grep -cE "BI_MAT|LOI_DAP|$HOME")"
assert "$sum0" "agy: không sửa DB gốc" "$(cat "$AG"/conversations/*.db "$AG2"/conversations/*.db | shasum)"
n=$(q 'len(E)'); $AING --full >/dev/null; assert "$n" "agy: quét lại --full thêm 0 dòng" "$(q 'len(E)')"
out=$(python3 - "$TMP" "$HOME" "$AG" "$U" <<'PY'
import subprocess, sys
tmp, home, ag, u = sys.argv[1:]; sys.path.insert(0, tmp)
from mkagy import *
c = db(ag + "/conversations/wal.db", [gm("r-w1", "gemini-4-neon", 1, 0, 1)], [req("r-w1", 1, 0, 1, st=2)], home, wal=True)
run = lambda: subprocess.run([sys.executable, u + "/agy_ingest.py"], capture_output=True, text=True).stdout
run(); c.execute("update steps set status=3"); c.commit(); print(run())  # phiên agy vẫn mở, dữ liệu mới chỉ ở -wal
PY
); assert "True" "agy: đọc được DB đang mở (WAL), request xong ở lần sau" "$(q '"r-w1" in u')"
echo "khong phai sqlite" > "$AG/conversations/hong.db"
python3 - "$TMP" "$HOME" "$AG" <<'PY'
import sys
tmp, home, ag = sys.argv[1:]; sys.path.insert(0, tmp)
from mkagy import *
db(ag + "/conversations/doi-schema.db", [], [(15, 3, pb((1, ts(T0))), None, None)], home)
db(ag + "/conversations/moi.db", [gm("r-moi", "gemini-4-neon", 1, 0, 1)], [req("r-moi", 1, 0, 1)], home)
PY
out=$($AING 2>&1); assert 0 "agy: DB hỏng vẫn exit 0" $?
assert "1 1 True" "agy: cảnh báo DB hỏng và DB đổi cấu trúc, vẫn đọc DB lành" "$(grep -c "hong.db" <<<"$out") $(grep -c "doi-schema.db" <<<"$out") $(q '"r-moi" in u')"
X='d["by"]["agent"]["agy"]["requests"] == '"$(q 'len(U)')"', d["tools"]["shell"]["unknown"]'
assert "(True, 1)" "report gồm agy, đếm riêng tool không rõ kết quả" "$(J 2>/dev/null)"
mkdir -p "$HOME/.claude/projects/p"; cp "$TMP/home/.claude/projects/p1/a0.jsonl" "$HOME/.claude/projects/p/"
$REP >/dev/null 2>&1; assert "agy claude" "report tự quét cả hai agent" "$(q '" ".join(sorted({e["agent"] for e in U}))')"
rm -rf "$TD/events"; $ING >/dev/null; $AING >/dev/null 2>&1; assert "True" "mất events/: quét Claude trước không làm mất dữ liệu agy" "$(q '"r1" in u')"

echo; printf '\033[1mTỔNG: %d test · %d PASS · %d FAIL\033[0m\n' "$T" "$P" "$F"
[ "$F" -eq 0 ]
