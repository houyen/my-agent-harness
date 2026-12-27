#!/usr/bin/env bash
# test-plan-files.sh — skills/plan/scripts/check_files.py: đọc mục Files của plan và so với git trong repo tạm.
set -euo pipefail
cd "$(dirname "$0")"
python3 -B - <<'PY'
from pathlib import Path
import subprocess
import sys
import tempfile

S = Path("skills/plan/scripts/check_files.py").resolve()
total = passed = 0


def check(cond, desc):
    global total, passed
    total += 1
    passed += bool(cond)
    print(f"  {'ok  ' if cond else 'FAIL'} {desc}")


PLAN = """# Plan
**Do not touch:** `locked/`
### File structure
- `lib/ghost.py`: chỉ mô tả
```markdown
**Files:** Edit `fenced.py`
```
### Task 1: a
**Files:** Edit `src/a.py:10-20,33` (`helper`, `other.py`) · Create `src/{b,c}.py`
**Do not touch:** `src/d.py`
**Verify:** `pytest tests/x.py`
- [ ] Step 1: sửa `src/step.py`
### Task 2: b
**Files:**
- Edit `src/d.py`
- Test `tests/**/*.py` · `app/(shop)/[id]/page.tsx`
## Khác
"""

with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    repo = tmp / "r"

    def git(*a):
        subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                        "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *a], check=True, capture_output=True)

    def write(name, text="x\n"):
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text, encoding="utf-8")

    def run(*a, plan="PLAN.md", cwd=None):
        return subprocess.run([sys.executable, "-B", str(S), str(repo / plan), *a], cwd=cwd or repo, capture_output=True, text=True)

    repo.mkdir()
    git("init", "-q", "-b", "main")
    write("PLAN.md", PLAN)
    for f in ("src/a.py", "src/d.py", "old.py", "sub/k.py"):
        write(f, f)
    git("add", "-A")
    git("commit", "-qm", "i")

    r = run("--strict")
    check(r.returncode == 0 and r.stdout.startswith("chưa đổi") and "0 file đã đổi" in r.stdout, "chưa đổi gì: đạt, liệt kê mục chưa làm")
    for f in ("src/a.py", "src/b.py", "src/c.py", "src/d.py", "tests/u/v/t.py", "app/(shop)/[id]/page.tsx"):
        write(f, "new")
    write("PLAN.md", PLAN + "\nđã tick\n")
    r = run("--strict")
    check(r.returncode == 0 and "6 file đã đổi · 0 cấm · 0 ngoài plan · 0 mục" in r.stdout,
          "số dòng, {b,c}, danh sách nhiều dòng, **, ngoặc và [id]; bỏ qua file plan; Task 2 được sửa file Task 1 cấm")
    r = run("--task", "1", "--strict")
    check(r.returncode == 1 and "CẤM: src/d.py" in r.stdout and "NGOÀI PLAN: tests/u/v/t.py" in r.stdout, "--task chỉ nhận file của task đó")

    for f in ("lib/ghost.py", "fenced.py", "other.py", "src/step.py", "tests/x.txt", "locked/k", "có dấu.py"):
        write(f)
    (repo / "old.py").rename(repo / "src/moved.py")
    r = run()
    outside = {x.split(": ", 1)[1] for x in r.stdout.splitlines() if x.startswith("NGOÀI PLAN")}
    check(r.returncode == 0 and outside == {"lib/ghost.py", "fenced.py", "other.py", "src/step.py", "tests/x.txt", "có dấu.py", "old.py", "src/moved.py"}
          and "CẤM: locked/k" in r.stdout, "báo file ngoài plan (cả đổi tên, tên có dấu) nhưng mặc định chỉ cảnh báo")
    check(run("--strict").returncode == 1, "--strict trả mã 1")
    check(run(cwd=repo / "sub").stdout == r.stdout, "chạy từ thư mục con cho cùng kết quả")

    git("switch", "-qc", "work")
    git("add", "-A")
    git("commit", "-qm", "w")
    check("0 file đã đổi" in run().stdout and "NGOÀI PLAN: old.py" in run("--base", "main").stdout, "việc đã commit cần --base")
    git("switch", "-q", "main")
    write("main-only.py")
    git("add", "-A")
    git("commit", "-qm", "m")
    git("switch", "-q", "work")
    check("main-only.py" not in run("--base", "main").stdout, "--base là nhánh đã tiến thêm: không tính commit của nhánh đó")

    write("none.md", "# Plan\n### Task 1: x\nkhông có gì\n")
    write("half.md", "### Task 1: x\n**Files:** `a`\n### Task 2: y\n")
    write("dup.md", "### Task 1: x\n**Files:** `a`\n### Task 1: y\n**Files:** `b`\n")
    write("empty.md", "# Plan\n")
    bad = [run(plan=p) for p in ("none.md", "half.md", "dup.md", "empty.md", "missing.md")]
    bad += [run("--task", "9"), run("--base", "no-such-ref"), run("--repo", str(tmp))]
    check(all(b.returncode == 2 and "không kiểm được" in b.stderr and "file đã đổi" not in b.stdout for b in bad),
          "thiếu Files, sai task, sai ref, ngoài repo: mã 2, không bao giờ báo đạt")
print(f"\nTỔNG: {total} test · {passed} PASS · {total - passed} FAIL")
sys.exit(passed != total)
PY
