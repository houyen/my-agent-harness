#!/usr/bin/env bash
# test-skill-trigger.sh — Kiểm offline 0 token cho bin/skill-trigger.py: dùng một lệnh `claude` giả, không gọi model.
set -euo pipefail
cd "$(dirname "$0")"

python3 -B - <<'PY'
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

RUNNER = Path("bin/skill-trigger.py").resolve()
MATRIX = Path("evals/triggers/pairs.json").resolve()
total = passed = 0


def check(cond, desc):
    global total, passed
    total += 1
    passed += bool(cond)
    print(f"  {'ok  ' if cond else 'FAIL'} {desc}")


FAKE = '''#!%s
import json, os, sys
from pathlib import Path
prompt = sys.stdin.read()
def emit(e): print(json.dumps(e))
def use(name, **i): emit({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": i}]}})
listed = sorted(p.parent.name for p in Path(".claude/skills").glob("*/SKILL.md"))
if "UNLISTED" in prompt: listed = []
emit({"type": "system", "subtype": "init", "skills": listed})
if "BUILTIN" in prompt: use("Skill", skill="debug")
if "IMPACT" in prompt: use("Grep", pattern="x"); use("Skill", skill="impact-check"); use("Skill", skill="safe-change")
if "NORESULT" in prompt: sys.exit(1)
if "APIERR" in prompt: emit({"type": "result", "subtype": "success", "is_error": True, "result": "limit"}); sys.exit(1)
if "MAXTURNS" in prompt: emit({"type": "result", "subtype": "error_max_turns", "is_error": True, "total_cost_usd": 0.01}); sys.exit(1)
emit({"type": "result", "subtype": "success", "is_error": False, "total_cost_usd": 0.01})
''' % sys.executable

with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    fake = tmp / "bin" / "claude"
    fake.parent.mkdir()
    fake.write_text(FAKE, encoding="utf-8")
    fake.chmod(0o755)
    env = {**os.environ, "PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}"}

    def run(cases, *extra):
        matrix, out = tmp / "m.json", tmp / "out.json"
        matrix.write_text(json.dumps(cases), encoding="utf-8")
        out.unlink(missing_ok=True)
        r = subprocess.run([sys.executable, str(RUNNER), str(matrix), "--json", str(out), *extra],
                           capture_output=True, text=True, env=env)
        return r, json.loads(out.read_text(encoding="utf-8")) if out.exists() else None

    r, rows = run([{"prompt": "IMPACT MAXTURNS", "expect": "impact-check"}, {"prompt": "BUILTIN", "expect": None}])
    check(r.returncode == 0 and [x["status"] for x in rows] == ["PASS", "PASS"],
          "tính skill đầu tiên của repo; hết lượt không phải lỗi; skill dựng sẵn không tính")
    r, rows = run([{"prompt": "IMPACT", "expect": "safe-change"}, {"prompt": "IMPACT", "expect": None},
                   {"prompt": "x", "expect": "fable5"}])
    check(r.returncode == 1 and [x["status"] for x in rows] == ["FAIL"] * 3, "gọi nhầm, gọi thừa và không gọi đều là FAIL")
    r, rows = run([{"prompt": p, "expect": None} for p in ("NORESULT", "APIERR")]
                  + [{"prompt": "IMPACT UNLISTED", "expect": "impact-check"}])
    check(r.returncode == 2 and [x["status"] for x in rows] == ["ERROR"] * 3, "lượt hỏng là ERROR, không tính là đạt")
    r, rows = run([{"prompt": "a", "expect": None}, {"prompt": "b", "expect": None}], "--only", "b")
    check(r.returncode == 0 and [x["prompt"] for x in rows] == ["b"], "--only lọc đúng prompt")
    bad = [[], [{"prompt": "x"}], [{"prompt": " ", "expect": None}], [{"prompt": "x", "expect": "khong-co"}]]
    check(all(run(c)[0].returncode == 2 for c in bad), "bảng prompt sai định dạng bị từ chối")

names = {p.parent.name for p in Path("skills").glob("*/SKILL.md")}
cases = json.loads(MATRIX.read_text(encoding="utf-8"))
check(all(c["expect"] is None or c["expect"] in names for c in cases) and any(c["expect"] is None for c in cases),
      "pairs.json: skill đều tồn tại và có prompt không được gọi skill")
r = subprocess.run([sys.executable, "-B", "-c", "import sys; sys.path[:0] = ['.', 'tests']; import test_cart; test_cart.test_cart_total()"],
                   cwd="evals/triggers/project", capture_output=True, text=True)
check(r.returncode == 0, "dự án mẫu chạy đúng")
print(f"\nTỔNG: {total} test · {passed} PASS · {total - passed} FAIL")
sys.exit(passed != total)
PY
