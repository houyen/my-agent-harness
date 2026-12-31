#!/usr/bin/env bash
# test-claim-check.sh — kiểm bin/claim-check.py trên transcript giả trong thư mục tạm (0 token).
set -euo pipefail
cd "$(dirname "$0")"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/out-claim-test.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT
PYTHONDONTWRITEBYTECODE=1 python3 - "$TMP" <<'PY'
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1])
tool = Path("bin/claim-check.py").resolve()
spec = importlib.util.spec_from_file_location("claim_check", tool)
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)

for cmd, want in (("bash test-rules.sh", False), ("pnpm verify", False), ("cd x && python3 -m unittest -q", False),
                  ("pytest -q | tail -3", True), ("set -o pipefail; pytest | tail", False), ("pytest; ls", True),
                  ("ls && pytest", False), ("git add tests/test_a.py", None), ("grep -n x test-rules.sh", None),
                  ("cat tests/a.py | head", None), ("rtk proxy grep pytest a", None), ("echo ok", None)):
    assert cc.test_run(cmd) is want, (cmd, cc.test_run(cmd))
for text, want in (("40/40 test đạt", True), ("12 tests pass", True), ("Toàn bộ test đều qua", True),
                   ("Tôi sẽ chạy test", False), ("2 test hỏng", False), ("bước 3/7", False)):
    assert bool(cc.CLAIM_RE.search(text)) is want, text

TS = "2026-01-01T00:00:00.000Z"
n = 0


def rec(kind, content, **kw):
    global n
    n += 1
    return {"type": kind, "uuid": f"u{n}", "timestamp": TS, "message": {"content": content}, **kw}


def bash(cmd, err=False):
    i = f"t{n}"
    return [rec("assistant", [{"type": "tool_use", "name": "Bash", "id": i, "input": {"command": cmd}}]),
            rec("user", [{"type": "tool_result", "tool_use_id": i, "is_error": err, "content": "x"}])]


def say(text):
    return rec("assistant", [{"type": "text", "text": text}])


secret = "ghp" + "_" + "abcdefghijklmnopqrstuvwxyz0123456789"
rows = [rec("user", "làm đi"), say("5/5 test đạt"), *bash("bash test-a.sh"), say("5/5 test đạt"),
        *bash("bash test-a.sh", err=True), say(f"6/6 test đạt {secret}"),
        rec("user", "nhắc", isMeta=True), rec("user", "<task-notification>x"), *bash("pytest | tail"), say("7/7 test đạt"),
        rec("user", "tiếp"), say("8/8 test đạt")]
f = root / "proj/s.jsonl"
f.parent.mkdir()
f.write_text("hỏng\n" + "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows + rows[1:2]), encoding="utf-8")
before = f.read_bytes()


def run(*args):
    return subprocess.run([sys.executable, str(tool), "--transcripts", str(root), *args], capture_output=True, text=True)


r = run("--days", "0", "--json")
assert r.returncode == 0, r.stderr
rep = json.loads(r.stdout)
assert rep["counts"] == {"supported": 2, "no_run": 1, "failed_last": 1, "earlier_run": 1}, rep["counts"]
assert rep["masked"] == 1 and [c["line"] for c in rep["review"]] == [3, 9, 16], rep
assert secret not in r.stdout + run("--days", "0").stdout, "lộ secret"
assert json.loads(run("--days", "1", "--json").stdout)["claims"] == 0, "ngoài cửa sổ phải bị loại"
assert json.loads(run("--days", "0", "--project", "khác", "--json").stdout)["transcripts"] == 0
assert run("--days", "-1").returncode == 2 and run("--top", "0").returncode == 2
assert f.read_bytes() == before, "phải chỉ đọc"

# Các ca do qc-code tìm ra (2026-12-31).
fails = []


def qc(name, ok):
    if not ok:
        fails.append(name)


def claims_of(name, *files):
    base = root / name
    base.mkdir()
    for i, rows_ in enumerate(files):
        (base / f"{i}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows_), encoding="utf-8")
    p = subprocess.run([sys.executable, str(tool), "--transcripts", str(base), "--days", "0", "--json"], capture_output=True, text=True)
    return json.loads(p.stdout) if p.returncode == 0 else {}


qc("qc-partial-pass-is-not-a-claim", claims_of("partial", [say("3/40 test pass"), say("0/5 pass")]).get("claims") == 0)
shared = [rec("user", "làm"), *bash("pytest"), say("5/5 test đạt")]
qc("qc-resumed-session-counted-once", claims_of("resumed", shared, shared + [say("6/6 test đạt")]).get("counts", {}).get("supported") == 2)
broken = rec("assistant", [{"type": "tool_use", "name": "Bash", "id": "z", "input": "pytest"}, {"type": "tool_use", "name": "Skill", "input": "x"}])
qc("qc-malformed-input-does-not-crash", claims_of("broken", [broken, say("5/5 test đạt")]).get("claims") == 1)
if fails:
    sys.exit("FAIL: " + ", ".join(fails))
print("claim-check: PASS")
PY
