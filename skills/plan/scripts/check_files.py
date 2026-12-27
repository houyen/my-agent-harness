#!/usr/bin/env python3
"""So file đã đổi trong git với mục **Files:** và **Do not touch:** của plan. Chỉ đọc, chỉ thư viện chuẩn.

  check_files.py PLAN.md [--task N] [--base REF] [--repo DIR] [--strict]

Đã đổi = khác với điểm rẽ nhánh từ REF (mặc định HEAD: chỉ việc chưa commit), cộng file mới chưa track (file bị
gitignore thì không thấy). Đã commit giữa chừng thì truyền --base là commit hoặc nhánh lúc bắt đầu. File có sẵn thay
đổi từ trước cũng bị báo: công cụ không biết ai sửa. Bản thân file plan luôn được phép đổi.
Mã thoát: 0 = chạy được, kể cả khi có cảnh báo; 1 = có file ngoài plan hoặc file cấm và dùng --strict; 2 = không kiểm
được (plan hoặc task thiếu **Files:**, sai REF, không phải repo git).
"""
import argparse
from pathlib import Path
import re
import subprocess
import sys

TASK = re.compile(r"^(#{1,6})\s+Task\s+(\w+)\b", re.I)
HEADING = re.compile(r"^(#{1,6})\s")
FIELD = re.compile(r"^\s*(?:[-*]\s+)?\*\*([^*]+?):?\*\*:?(.*)$")
STEP = re.compile(r"^\s*[-*]\s+\[[ xX]\]")
FENCE = re.compile(r"^\s*(```+|~~~+)")
LINES = re.compile(r":\d[\d,\s–-]*$")


def expand(path):
    m = re.search(r"\{([^{}]*,[^{}]*)\}", path)
    if not m:
        return [path]
    return [p for part in m.group(1).split(",") for p in expand(path[:m.start()] + part.strip() + path[m.end():])]


def paths_in(text):
    """Lấy đường dẫn trong `...`; bỏ phần trong ngoặc đơn vì đó là chú thích (tên hàm, vị trí)."""
    out, depth = [], 0
    for i, part in enumerate(text.split("`")):
        if i % 2 == 0:
            depth = max(0, depth + part.count("(") - part.count(")"))
        elif depth == 0 and part.strip():
            path = LINES.sub("", part.strip())
            out += [p[2:] if p.startswith("./") else p for p in expand(path)]
    return out


def parse_plan(text):
    """Trả {tên task hoặc None: {"files": [...], "deny": [...]}}; None là phần nằm ngoài mọi task."""
    tasks, name, level, field, fence = {None: {"files": [], "deny": []}}, None, 0, None, None
    for line in text.splitlines():
        m = FENCE.match(line)
        if m:
            if fence is None:
                fence = m.group(1)
            elif m.group(1).startswith(fence):
                fence = None
            field = None
            continue
        if fence:
            continue
        if HEADING.match(line):
            depth, m, field = len(HEADING.match(line).group(1)), TASK.match(line), None
            if m:
                name, level = m.group(2), depth
                if name in tasks:
                    raise ValueError(f"plan có hai Task {name}")
                tasks[name] = {"files": [], "deny": []}
            elif depth <= level:
                name, level = None, 0
            continue
        m = FIELD.match(line)
        if m:
            field = {"files": "files", "do not touch": "deny"}.get(m.group(1).strip().lower())
            line = m.group(2)
        elif STEP.match(line):
            field = None
        if field:
            tasks[name][field] += paths_in(line)
    return tasks


def matches(path, pattern):
    if path == pattern or (pattern.endswith("/") and path.startswith(pattern)):
        return True
    rx = "".join({"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*", "?": "[^/]"}.get(t, re.escape(t))
                 for t in re.findall(r"\*\*/|\*\*|\*|\?|[^*?]+", pattern))
    return re.fullmatch(rx, path) is not None


def hit(path, patterns):
    return any(matches(path, p) for p in patterns)


def git(repo, *args):
    res = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if res.returncode:
        raise ValueError(res.stderr.decode("utf-8", "replace").strip() or f"git {args[0]} lỗi")
    return res.stdout.decode("utf-8", "surrogateescape")


def changed_files(repo, base):
    root = Path(git(repo, "rev-parse", "--show-toplevel").rstrip("\n"))
    start = git(root, "merge-base", base, "HEAD").strip()
    names = git(root, "diff", "--name-only", "--no-renames", "--no-relative", "-z", start, "--")
    names += git(root, "ls-files", "--others", "--exclude-standard", "-z")
    return root, sorted(set(filter(None, names.split("\0"))))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan", type=Path)
    ap.add_argument("--task", help="chỉ kiểm một task, ví dụ 2")
    ap.add_argument("--base", default="HEAD", help="commit hoặc nhánh lúc bắt đầu làm (mặc định HEAD)")
    ap.add_argument("--repo", type=Path, default=Path("."))
    ap.add_argument("--strict", action="store_true", help="mã thoát 1 khi có file ngoài plan hoặc file cấm")
    args = ap.parse_args(argv)
    try:
        tasks = parse_plan(args.plan.read_text(encoding="utf-8"))
        common = tasks.pop(None)
        if args.task is not None:
            if args.task not in tasks:
                raise ValueError(f"plan không có Task {args.task}")
            tasks = {args.task: tasks[args.task]}
        missing = [name for name, t in tasks.items() if not t["files"]]
        if missing:
            raise ValueError("thiếu **Files:** ở Task " + ", ".join(missing))
        if not tasks and not common["files"]:
            raise ValueError("plan không có mục **Files:** nào")
        root, changed = changed_files(args.repo, args.base)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"không kiểm được: {exc}", file=sys.stderr)
        return 2
    allow = common["files"] + [p for t in tasks.values() for p in t["files"]]
    # File cấm của một task không áp cho task khác đã khai file đó; cấm ở cấp plan thì áp cho mọi task.
    task_deny = [p for t in tasks.values() for p in t["deny"]]
    plan = args.plan.resolve()
    changed = [c for c in changed if (root / c).resolve() != plan]
    denied = [c for c in changed if hit(c, common["deny"]) or (hit(c, task_deny) and (args.task or not hit(c, allow)))]
    outside = [c for c in changed if c not in denied and not hit(c, allow)]
    untouched = [p for p in dict.fromkeys(allow) if not any(matches(c, p) for c in changed)]
    for label, names in (("CẤM", denied), ("NGOÀI PLAN", outside), ("chưa đổi", untouched)):
        for name in names:
            print(f"{label}: {name.encode('utf-8', 'backslashreplace').decode()}")
    print(f"{len(changed)} file đã đổi · {len(denied)} cấm · {len(outside)} ngoài plan · {len(untouched)} mục trong plan chưa đổi")
    return 1 if args.strict and (denied or outside) else 0


if __name__ == "__main__":
    sys.exit(main())
