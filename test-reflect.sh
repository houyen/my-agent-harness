#!/usr/bin/env bash
# test-reflect.sh — kiểm bin/harness-reflect.py trên fixture tạm (không chạm log thật, kiểm read-only).
set -euo pipefail
cd "$(dirname "$0")"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/out-reflect-test.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT
PYTHONDONTWRITEBYTECODE=1 python3 - "$TMP" <<'PY'
import datetime
import importlib.util
import json
import os
import shutil
import site
import subprocess
import sys
import time
from pathlib import Path

root = Path(sys.argv[1]).resolve()
source = Path.cwd()
repo = root / "repo"
home = root / "home"
ws = root / "ws"
(repo / "bin").mkdir(parents=True)
for f in ("harness-reflect.py", "harness_audit.py", "transcript_scan.py", "claim-check.py"):
    shutil.copyfile(source / "bin" / f, repo / "bin" / f)
shutil.copyfile(source / "policy.yaml", repo / "policy.yaml")
tool = repo / "bin/harness-reflect.py"
policy = repo / "policy.yaml"
home.mkdir()

fails = 0
total = 0


def check(cond, msg):
    global fails, total
    total += 1
    if cond:
        print(f"  \033[1;32mok\033[0m  {msg}")
    else:
        fails += 1
        print(f"  \033[1;31mFAIL\033[0m {msg}")


def snapshot():
    out = {}
    for base, dirs, files in os.walk(root):
        for n in dirs + files:
            p = Path(base) / n
            st = p.lstat()
            if p.is_symlink():
                data = os.readlink(p)
            elif p.is_file():
                data = p.read_bytes()
            else:
                data = None
            out[str(p)] = (st.st_mode, st.st_size, st.st_mtime_ns, st.st_ctime_ns, data)
    return out


now = datetime.datetime.now()


def ago(days=0, minutes=0):
    return (now - datetime.timedelta(days=days, minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%S")


def epoch(days=0, minutes=0):
    return int(time.time() - days * 86400 - minutes * 60)


def jl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join((r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)) + "\n" for r in rows), encoding="utf-8")


def mkproj(name, audit=None, decisions=None, installed=False):
    p = ws / name
    p.mkdir(parents=True, exist_ok=True)
    if installed:
        (p / "harness/poc-vendor-neutral").mkdir(parents=True, exist_ok=True)
        (p / "harness/poc-vendor-neutral/policy.yaml").write_text("rules: {}\n")
    if audit is not None:
        jl(p / ".claude/audit/audit.jsonl", audit)
    if decisions is not None:
        jl(p / ".claude/audit/decisions.jsonl", decisions)
    return p


def run(*args, env=None, expect=0, pre=None):
    e = {"PATH": os.environ["PATH"], "HOME": str(home), "SKILL_HINT_LOG": str(root / "no-such-skill-hint.log"),
         "CLAUDE_PROJECT_DIR": str(root / "no-such-project"),
         # giữ user-site của tiến trình cha khi HOME tạm để tiến trình con thấy cùng PyYAML
         "PYTHONUSERBASE": site.getuserbase()}
    if "PYTHONNOUSERSITE" in os.environ:
        e["PYTHONNOUSERSITE"] = os.environ["PYTHONNOUSERSITE"]
    e.update(env or {})
    before = snapshot()
    pol = [] if ("--policy" in args or expect != 0) else ["--policy", str(policy)]
    r = subprocess.run([sys.executable, str(tool), *pol, *args], capture_output=True, text=True, env=e, cwd=str(root))
    after = snapshot()
    check(before == after, f"read-only: cây fixture nguyên vẹn sau `{' '.join(args)[:70]}`")
    check(not list(root.rglob("__pycache__")) and not list(root.rglob("*.pyc")), "không sinh __pycache__/.pyc")
    check(r.returncode == expect, f"exit {expect} (thực tế {r.returncode}) `{' '.join(args)[:70]}`")
    return r


def jrun(*args, **kw):
    r = run(*args, "--json", **kw)
    check(r.stderr == "", "stderr trống khi --json")
    try:
        return json.loads(r.stdout)
    except ValueError:
        check(False, "stdout là JSON hợp lệ")
        return {}


SECRETS = ["ghp" + "_" + "abcdefghijklmnopqrstuvwxyz0123456789",
           "sk-ant" + "-api03-abcdefghijklmnopqrstuvwx",
           "secret123", "supersecret", "u:pass@host"]

# ── dữ liệu fixture ────────────────────────────────────────────────────────────
proj_a = mkproj("proj-a", installed=True, audit=[
    {"ts": ago(5), "tool": "Edit", "path": str(ws / "proj-a/bin/app.py")},
    {"ts": ago(4), "tool": "Edit", "path": "bin/app.py"},
    {"ts": ago(3), "tool": "Write", "path": "./bin/app.py"},
    {"ts": ago(3), "tool": "MultiEdit", "path": "README.md"},
    {"ts": ago(2), "tool": "Bash", "cmd": "git status"},
    {"ts": ago(2), "tool": "Bash", "cmd": "FOO=1 git log"},
    {"ts": ago(1), "tool": "Bash", "cmd": "API_KEY=secret123 python3 x.py"},
    {"ts": ago(1), "tool": "Bash", "cmd": "curl -H 'Authorization: Bearer supersecret' https://u:pass@host/x " + SECRETS[0] + " " + SECRETS[1]},
    {"ts": ago(60), "tool": "Edit", "path": "old.py"},
], decisions=[
    {"ts": ago(5), "rule": "R22", "name": "orca-browser-only", "verdict": "block", "tool": "Bash", "subject": "open https://a.com/x?token=" + SECRETS[0]},
    {"ts": ago(4), "rule": "R22", "name": "orca-browser-only", "verdict": "block", "tool": "Bash", "subject": "open https://b.com"},
    {"ts": ago(3), "rule": "R22", "name": "orca-browser-only", "verdict": "block", "tool": "Bash", "subject": "open -a Safari"},
    {"ts": ago(3), "rule": "R22", "tool": "Bash", "subject": "API_KEY=secret123 open https://c.com"},
    {"ts": ago(2), "rule": "R3", "name": "legacy", "verdict": "block", "tool": "Bash", "subject": "x"},
    {"ts": ago(2), "rule": "R22", "verdict": "allow", "tool": "Bash", "subject": "open https://ignored.com"},
    {"ts": ago(60), "rule": "R22", "verdict": "block", "tool": "Bash", "subject": "open https://old.com"},
])
mkproj("proj-b", audit=[{"ts": ago(1), "tool": "Edit", "path": "README.md"}])
mkproj("proj-c", installed=True)
(ws / "plain").mkdir()

hint_a = ([{"ts": epoch(0, 50 - 10 * i), "skill": "orca-issue", "phrase": "bug"} for i in range(5)]
          + [{"ts": epoch(2 + i), "skill": "orca-issue", "phrase": "bug"} for i in range(2)]
          + [{"ts": epoch(3 + i), "skill": "orca-issue", "phrase": "lỗi"} for i in range(1)]
          + [{"ts": epoch(5 + i), "skill": f"s{i}", "phrase": f"p{i}"} for i in range(4)])
hint_b = [{"ts": epoch(1 + i, 600 * i), "skill": f"s{i % 5}", "phrase": f"p{i}"} for i in range(12)]
log_a, log_b = root / "hint-a.log", root / "hint-b.log"
jl(log_a, hint_a)
jl(log_b, hint_b)

# ═══ 1. happy path đa dự án & --discover ═══
print("[1] happy path & --discover")
j = jrun("--project", str(ws / "proj-a"), "--discover", str(ws), "--skill-hint-log", str(log_a))
keys = {"schema_version", "generated_at", "window", "sources", "summary", "skill_hints", "policy_rules",
        "blocked_patterns", "tool_activity", "findings", "warnings", "limitations"}
check(j.get("schema_version") == 1 and keys <= set(j), "JSON schema_version 1 đủ khóa top-level")
names = [p["name"] for p in j["sources"]["projects"]]
check(names == ["proj-a", "proj-b", "proj-c"], f"discover dedup + nhận cả 2 dấu hiệu, bỏ thư mục trơn: {names}")
check(j["summary"]["projects_scanned"] == 3 and j["summary"]["projects_with_audit"] == 2
      and j["summary"]["projects_with_decisions"] == 1, "summary đếm dự án đúng")
r = run("--project", str(ws / "proj-a"), "--discover", str(ws), "--skill-hint-log", str(log_a))
check("── Giới hạn phép đo ──" in r.stdout and r.stderr == "", "text: có tiêu đề giới hạn, stderr trống")
r = run("--discover", str(root / "empty-dir-nope"))
check("không tìm thấy dự án" in r.stdout and "dự án: 0" in r.stdout, "discover 0 dự án: cảnh báo, không rơi về cwd")
r = run()   # mặc định: CLAUDE_PROJECT_DIR (không tồn tại)
check("Dự án không tồn tại" in r.stdout, "mặc định dùng CLAUDE_PROJECT_DIR")

# ═══ 2. cửa sổ --days ═══
print("[2] --days")
j30 = jrun("--project", str(proj_a), "--skill-hint-log", str(log_a))
j0 = jrun("--project", str(proj_a), "--skill-hint-log", str(log_a), "--days", "0")
check(j30["summary"]["audit_events"] == 8 and j0["summary"]["audit_events"] == 9, "audit: --days 30 bỏ bản ghi 60 ngày, --days 0 giữ")
check(j30["summary"]["decision_blocks"] == 5 and j0["summary"]["decision_blocks"] == 6, "decisions (chỉ verdict block/trống) theo cửa sổ")
check(j0["window"]["all_time"] is True and j0["window"]["since"] is None, "window.all_time khi --days 0")
check(j30["skill_hints"]["total"] == 12 and j0["skill_hints"]["total"] == 12, "skill-hint epoch int parse được")
jr = jrun("--project", str(proj_a), "--skill-hint-log", str(log_a), "--days", "3")
check(jr["skill_hints"]["total"] == 6, f"--days 3 lọc skill-hint epoch ({jr['skill_hints']['total']})")

# ═══ 3. trigger nhiễu skill-hint ═══
print("[3] trigger nhiễu skill-hint")
sigs = {(n["signal"], n["skill"]) for n in j30["skill_hints"]["noisy_triggers"]}
check(("dominant_skill", "orca-issue") in sigs, "dominant_skill")
check(("broad_phrase", "orca-issue") in sigs, "broad_phrase")
check(("burst_trigger", "orca-issue") in sigs, "burst_trigger")
bt = next(n for n in j30["skill_hints"]["noisy_triggers"] if n["signal"] == "burst_trigger")
check(bt["max_in_1h"] >= 3 and bt["phrase"] == "bug", "burst: max_in_1h và phrase chính")
jb = jrun("--project", str(proj_a), "--skill-hint-log", str(log_b))
check(jb["skill_hints"]["noisy_triggers"] == [] and jb["skill_hints"]["total"] == 12, "phân bố đều → noisy_triggers rỗng")

# ═══ 3b. gợi ý ↔ lượt dùng skill (skillUsage của Claude Code) ═══
print("[3b] gợi ý ↔ lượt dùng")
def usage(name, data):
    p = root / name
    p.write_text(data if isinstance(data, str) else json.dumps(data))
    return str(p)
def ju(path, log=log_a, **kw):
    return jrun("--project", str(proj_a), "--skill-hint-log", str(log), "--claude-state", path, **kw)
def unused(rep):
    return [f for f in rep["findings"] if f["category"] == "skill_hint_unused"]
old = usage("st-old.json", {"oauthAccount": {"emailAddress": "SENTINEL-PII"}, "skillUsage": {"orca-issue": {"usageCount": 4, "lastUsedAt": epoch(20) * 1000}}})
ju1 = ju(old)
row = next(e for e in ju1["skill_hints"]["by_skill"] if e["skill"] == "orca-issue")
check(row["lifetime_uses"] == 4 and row["last_used"] and row["used_since_first_hint"] is False, "dùng trước gợi ý đầu tiên → chưa dùng từ khi được gợi ý")
check(len(unused(ju1)) == 1 and "orca-issue" in unused(ju1)[0]["message"], "gợi ý ≥5 mà không dùng → finding, skill gợi ý ít thì không")
check("SENTINEL-PII" not in json.dumps(ju1), "chỉ lấy skillUsage, không lộ khoá khác")
ju2 = ju(usage("st-new.json", {"skillUsage": {"orca-issue": {"usageCount": 5, "lastUsedAt": epoch(0) * 1000}}}))
check(unused(ju2) == [] and ju2["skill_hints"]["by_skill"][0]["used_since_first_hint"] is True, "dùng sau gợi ý → không báo")
ju3 = ju(usage("st-none.json", {"skillUsage": {}}))
check(len(unused(ju3)) == 1 and ju3["skill_hints"]["by_skill"][0]["lifetime_uses"] == 0, "chưa từng dùng → báo, 0 lượt")
for label, path, want in (("thiếu file", str(root / "st-missing.json"), "missing"), ("JSON hỏng", usage("st-bad.json", "{oops"), "invalid"),
                          ("thiếu khoá", usage("st-nokey.json", {"a": 1}), "unavailable"), ("sai kiểu", usage("st-type.json", {"skillUsage": [1]}), "unavailable")):
    jx = ju(path)
    check(jx["sources"]["skill_usage"]["status"] == want and unused(jx) == []
          and jx["skill_hints"]["by_skill"][0]["lifetime_uses"] is None, f"{label} → {want}, không kết luận")
jw = ju(usage("st-weird.json", {"skillUsage": {"orca-issue": {"usageCount": "x", "lastUsedAt": None}, "s0": 7}}))
check(unused(jw) == [] and jw["skill_hints"]["by_skill"][0]["lifetime_uses"] is None, "mục hỏng → không rõ, không kết luận")
r = run("--project", str(proj_a), "--skill-hint-log", str(log_a), "--claude-state", old)
check("đã dùng 4 lần" in r.stdout, "text in số lượt dùng")

# ═══ 4. đối chiếu policy ═══
print("[4] policy ↔ decisions")
try:
    import yaml  # noqa: F401
    have_yaml = True
except ImportError:
    have_yaml = False
pr = j30["policy_rules"]
if have_yaml:
    check(pr["status"] == "loaded", "policy loaded")
    check([a["id"] for a in pr["active_blocking_rules"]] == ["R22"], "active gồm R22")
    z = {x["id"]: x for x in pr["zero_hit_blocking_rules"]}
    check(z.get("R20", {}).get("assessment") == "optional_zero_hits" and z["R20"]["optional"] is True, "R20 optional_zero_hits")
    check("R3" in pr["unlisted_rules_in_logs"], "R3 nằm trong unlisted_rules_in_logs")
    check(not ({"R4", "R8", "R19", "R21"} & set(z)), "rule không chặn không nằm trong zero_hit")
else:
    check(pr["status"] == "degraded_no_pyyaml", "máy không có pyyaml → degraded_no_pyyaml")
    check({a["id"] for a in pr["active_blocking_rules"]} == {"R22", "R3"} and pr["zero_hit_blocking_rules"] == [], "degraded: active lấy từ decisions")
spec = importlib.util.spec_from_file_location("hr", tool)
hr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hr)
pol = {"rules": {
    "a": {"id": "R20", "name": "self-docs", "kind": "require_frontmatter", "enforce_at": ["session", "repo"], "optional": True},
    "b": {"id": "R22", "name": "browser", "kind": "hook_event", "enforce_at": ["session"], "blocking": True},
    "c": {"id": "R4", "name": "audit", "kind": "hook_event", "enforce_at": ["session"], "blocking": False},
    "d": {"id": "R9", "name": "ci", "kind": "deny_write", "enforce_at": ["repo"]}}}
sess, repo_only, other, ids = hr.classify_policy(pol)
check(set(sess) == {"R20", "R22"} and repo_only == 1 and other == 1 and sess["R20"]["optional"], "classify_policy: session/repo-only/non-blocking")

# ═══ 5. mẫu bị chặn lặp lại ═══
print("[5] mẫu bị chặn R22 & R20")
proj_d = mkproj("proj-d", installed=True, decisions=[
    {"ts": ago(1), "rule": "R20", "name": "self-docs-canonical", "verdict": "block", "tool": "Write",
     "subject": str(ws / "proj-d/self-docs/a.md"), "match": "thiếu YAML frontmatter"},
    {"ts": ago(1), "rule": "R20", "name": "self-docs-canonical", "verdict": "block", "tool": "Edit",
     "subject": "self-docs/a.md", "match": "thiếu YAML frontmatter"},
    {"ts": ago(1), "rule": "R20", "name": "self-docs-canonical", "verdict": "block", "tool": "Write",
     "subject": "self-docs/b.md", "match": "entity_type không hợp lệ: foo"},
])
jp = jrun("--project", str(proj_a), "--project", str(proj_d), "--skill-hint-log", str(log_b))
bp = {(b["rule"], b["pattern"]): b for b in jp["blocked_patterns"]}
check(bp[("R22", "open <url>")]["count"] == 3 and bp[("R22", "open <url>")]["unique_subjects"] == 3, "R22 gom open <url> (3 URL khác nhau)")
check(("R22", "open -a <browser>") in bp, "R22 tách open -a")
ex = bp[("R20", "thiếu YAML frontmatter")]
check(ex["count"] == 2 and ex["unique_subjects"] == 1 and ex["examples"] == ["self-docs/a.md"], "R20 chuẩn hoá path tương đối, gom theo lý do")
check(("R20", "entity_type không hợp lệ") in bp, "R20 nhóm entity_type")
check(any(f["category"] == "repeated_block" for f in jp["findings"]), "finding repeated_block")

# ═══ 6. tool-call & --top ═══
print("[6] tool activity & --top")
ta = j30["tool_activity"]
f0 = ta["top_files"][0]
check(f0["path"] == "bin/app.py" and f0["count"] == 3 and f0["by_tool"] == {"Edit": 2, "Write": 1}, "path tuyệt đối/tương đối/./ gộp đúng 1 file")
check({e["tool"]: e["count"] for e in ta["by_tool"]} == {"Bash": 4, "Edit": 2, "Write": 1, "MultiEdit": 1}
      and ta["by_tool"][0]["share_pct"] == 50.0, "phân bố tool & %")
heads = {h["head"]: h["count"] for h in ta["top_bash_heads"]}
check(heads.get("git") == 2 and heads.get("python3") == 1, "đầu lệnh Bash bỏ KEY=val")
jt = jrun("--project", str(proj_a), "--skill-hint-log", str(log_a), "--top", "2")
check(len(jt["tool_activity"]["top_files"]) == 2 and len(jt["tool_activity"]["by_tool"]) == 2
      and len(jt["skill_hints"]["by_skill"]) == 2, "--top 2 cắt bảng")

# ═══ 7. redaction ═══
print("[7] redaction")
for out in (run("--project", str(proj_a), "--skill-hint-log", str(log_a), "--days", "0").stdout,
            json.dumps(jrun("--project", str(proj_a), "--skill-hint-log", str(log_a), "--days", "0"), ensure_ascii=False),
            run("--project", str(proj_a), "--skill-hint-log", str(log_a), "--top", "50").stdout):
    leaked = [s for s in SECRETS if s in out]
    check(not leaked, f"không lộ secret ({leaked})")
check("***" in json.dumps(jp, ensure_ascii=False), "secret được thay bằng ***")

# ═══ 8. dữ liệu bẩn & thiếu file ═══
print("[8] dữ liệu bẩn")
dirty = mkproj("proj-dirty", audit=[
    "{broken json", "[]", '"str"', "123", "null", "",
    {"tool": "Edit", "path": "a.py"},
    {"ts": "bad-ts", "tool": "Edit", "path": "a.py"},
    {"ts": None, "tool": "Bash", "cmd": "ls"},
    {"ts": ago(1), "tool": "Edit", "path": "a.py"},
    {"ts": ago(1), "tool": ["x"], "path": 5},
], decisions=["not json", {"ts": "t1", "rule": "R22", "tool": "Bash", "subject": "open https://z.com"},
              {"ts": ago(1), "rule": "R22", "tool": "Bash", "subject": None}])
jl(root / "dirty-hint.log", ["oops", {"ts": "no", "skill": "x", "phrase": "y"}, {"ts": epoch(1), "skill": "ok", "phrase": "p"},
                             {"ts": epoch(1), "skill": 5}, [1]])
jd = jrun("--project", str(dirty), "--project", str(ws / "plain"), "--skill-hint-log", str(root / "dirty-hint.log"))
pd = next(p for p in jd["sources"]["projects"] if p["name"] == "proj-dirty")
check(pd["malformed_lines"] == 6, f"malformed_lines đếm đúng ({pd['malformed_lines']})")
check(pd["bad_timestamps"] == 4 and pd["skipped_bad_timestamp"] == 4, f"bad_timestamps/skipped đúng ({pd['bad_timestamps']}/{pd['skipped_bad_timestamp']})")
sh = jd["sources"]["skill_hint_log"]
check(sh["in_window"] == 1 and sh["malformed_lines"] >= 3 and sh["bad_timestamps"] == 1, "skill-hint dirty đếm đúng")
check(jd["warnings"] and len(jd["limitations"]) == 5, "warnings có, limitations vẫn đủ 5")
jd0 = jrun("--project", str(dirty), "--days", "0", "--skill-hint-log", str(root / "dirty-hint.log"))
check(jd0["summary"]["audit_events"] == 5 and jd0["summary"]["skill_hints"] == 2, "--days 0 giữ cả bản ghi ts hỏng")
jm = jrun("--project", str(ws / "plain"), "--skill-hint-log", str(root / "missing.log"))
check(jm["sources"]["skill_hint_log"]["exists"] is False and jm["summary"]["audit_events"] == 0
      and any("skill-hint.log" in w for w in jm["warnings"]), "thiếu mọi log → exit 0 + warnings")
za = [z["assessment"] for z in jm["policy_rules"]["zero_hit_blocking_rules"]]
check(not have_yaml or set(za) == {"insufficient_data"}, "không có dữ liệu → insufficient_data, không kết luận rule chết")
jdir = jrun("--project", str(ws / "plain"), "--skill-hint-log", str(root))   # skill-hint-log là thư mục
check(jdir["sources"]["skill_hint_log"]["exists"] is False, "skill-hint-log là thư mục → coi như thiếu")
je = jrun("--project", str(ws / "plain"), env={"SKILL_HINT_LOG": str(log_a)})
check(je["summary"]["skill_hints"] == 12, "env SKILL_HINT_LOG được dùng")
jpol = jrun("--project", str(ws / "plain"), "--policy", str(root / "nope.yaml"), "--skill-hint-log", str(log_b))
jbad = (root / "bad-policy.yaml")
jbad.write_text("rules: [unclosed\n")
jbad_r = jrun("--project", str(ws / "plain"), "--policy", str(jbad), "--skill-hint-log", str(log_b))
check(jpol["policy_rules"]["status"] == ("missing" if have_yaml else "degraded_no_pyyaml")
      and jbad_r["policy_rules"]["status"] in ("invalid", "degraded_no_pyyaml"), "policy thiếu/hỏng → hạ cấp, exit 0")

# ═══ 8b. skill trong workflow ↔ lượt gọi thật ═══
print("[8b] skill trong workflow")
sk = root / "skills-installed"
for n, extra in (("used-auto", ""), ("used-typed", ""), ("idle", ""), ("blocked", ""), ("blocked-typed", ""),
                 ("manual", "disable-model-invocation: true\n"), ("outside", "")):
    (sk / n).mkdir(parents=True)
    (sk / n / "SKILL.md").write_text(f"---\nname: {n}\ndescription: x\n{extra}---\nbody\n")
flow = root / "flow"
flow.mkdir()
(flow / "W.md").write_text("`used-auto` -> `/used-typed` -> `idle` + `blocked` / `blocked-typed`, `manual`, `not-installed`\n")
conf = root / "settings.json"
conf.write_text(json.dumps({"skillOverrides": {"blocked": "off", "blocked-typed": "user-invocable-only"}}))


def iso_utc(days):
    return (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def call(skill, uid, days=1):
    return {"type": "assistant", "uuid": uid, "timestamp": iso_utc(days),
            "message": {"content": [{"type": "tool_use", "name": "Skill", "id": uid, "input": {"skill": skill}}]}}


def typed(skill, uid, days=1):
    return {"type": "user", "uuid": uid, "timestamp": iso_utc(days),
            "message": {"content": f"<command-name>/{skill}</command-name>"}}


tr = root / "transcripts"
jl(tr / "p/a.jsonl", [call("used-auto", "u1"), typed("used-typed", "u2"), typed("blocked-typed", "u3"),
                      call("idle", "u4", days=90), call("outside", "u5"), "not json"])
jl(tr / "p/b.jsonl", [call("used-auto", "u1")])   # phiên nối tiếp chép lại bản ghi cũ: không đếm hai lần
wf_args = ("--project", str(ws / "plain"), "--workflow", str(flow), "--transcripts", str(tr), "--skills-dir", str(sk), "--settings", str(conf))
jw1 = jrun(*wf_args)
rows = {r["skill"]: r for r in jw1["workflow_skills"]["skills"]}
check(set(rows) == {"used-auto", "used-typed", "idle", "blocked", "blocked-typed", "manual"}, "chỉ lấy skill đã cài và có tên trong workflow")
check(rows["used-auto"]["auto_calls"] == 1 and rows["used-typed"]["typed_calls"] == 1, "đếm tự gọi / gõ tay, bỏ bản ghi trùng uuid")
cats = {f["category"]: f["skills"] for f in jw1["findings"] if f["category"].startswith("workflow_skill")}
check(cats == {"workflow_skill_blocked": ["blocked"], "workflow_skill_unused": ["idle"], "workflow_skill_manual_unused": ["manual"]},
      f"phân đúng ba nhóm chưa dùng ({cats})")
jw2 = jrun(*wf_args, "--workflow-days", "0")
check(all(f.get("skills") != ["idle"] for f in jw2["findings"]), "--workflow-days 0 tính cả lượt gọi cũ")
check(jrun("--project", str(ws / "plain"))["workflow_skills"] is None, "không có --workflow thì không đọc transcript")
jw3 = jrun(*wf_args[:4], "--transcripts", str(root / "none"), "--skills-dir", str(sk), "--settings", str(conf))
check(not any(f["category"].startswith("workflow_skill") for f in jw3["findings"]) and any("transcript" in w for w in jw3["warnings"]),
      "không có transcript → cảnh báo, không kết luận")

qc_tr = root / "qc-transcripts"
bad_call = call("x", "u9")
bad_call["message"]["content"][0]["input"] = "x"
jl(qc_tr / "p/a.jsonl", [bad_call, call("used-auto", "u10")])
conf_bad = root / "settings-bad.json"
conf_bad.write_text('{"skillOverrides": ["x"]}')
r = subprocess.run([sys.executable, str(tool), "--project", str(ws / "plain"), "--workflow", str(flow), "--transcripts", str(qc_tr),
                    "--skills-dir", str(sk), "--settings", str(conf_bad), "--json"], capture_output=True, text=True, cwd=str(root))
check(r.returncode == 0, "qc-malformed-skill-input-and-overrides: dữ liệu sai kiểu không làm sập báo cáo")

# ═══ 9. thiếu pyyaml ═══
print("[9] degraded khi thiếu pyyaml")
shim = root / "shim"
shim.mkdir()
(shim / "yaml.py").write_text("raise ImportError('shim: no yaml')\n")
r = run("--project", str(proj_a), "--skill-hint-log", str(log_a), "--json", env={"PYTHONPATH": str(shim)})
jy = json.loads(r.stdout)
check(jy["policy_rules"]["status"] == "degraded_no_pyyaml" and jy["sources"]["policy"]["pyyaml_available"] is False,
      "status degraded_no_pyyaml")
check(jy["summary"]["audit_events"] == 8 and jy["summary"]["decision_blocks"] == 5 and jy["summary"]["skill_hints"] == 12,
      "vẫn đọc đủ audit/decisions/skill-hint")
check(any("pyyaml" in w for w in jy["warnings"]) and jy["policy_rules"]["zero_hit_blocking_rules"] == [], "cảnh báo thiếu pyyaml, bỏ zero_hit")
check({a["id"] for a in jy["policy_rules"]["active_blocking_rules"]} == {"R22", "R3"}, "active lấy từ decisions")

# ═══ 10. lỗi tham số & limitations ═══
print("[10] tham số & limitations")
for bad in (["--days", "-1"], ["--top", "0"], ["--unknown-flag"], ["--days", "abc"], ["--top"]):
    run(*bad, expect=2)
for args in (["--project", str(ws / "plain")], ["--project", str(ws / "plain"), "--json"], ["--project", str(proj_a)]):
    r = run(*args, "--skill-hint-log", str(root / "missing.log"))
    out = r.stdout
    if "--json" in args:
        check(json.loads(out)["limitations"] == hr.LIMITATIONS, "limitations JSON đủ 5 dòng")
    else:
        check(all(l in out for l in hr.LIMITATIONS) and len(hr.LIMITATIONS) == 5, "text in đủ 5 dòng giới hạn")
check(os.access(source / "bin/harness-reflect.py", os.X_OK), "bin/harness-reflect.py có +x")
check(os.access(source / "test-reflect.sh", os.X_OK), "test-reflect.sh có +x")

print(f"\n{total - fails}/{total} PASS" if not fails else f"\n{fails}/{total} FAIL")
sys.exit(1 if fails else 0)
PY
