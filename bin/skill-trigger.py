#!/usr/bin/env python3
"""Đo xem model có tự gọi đúng skill không, bằng một bảng prompt. GỌI MODEL THẬT, có tốn quota.

  skill-trigger.py evals/triggers/pairs.json [--model haiku] [--max-turns 3] [--only CHUỖI] [--json FILE]

Mỗi dòng của bảng: {"prompt": "...", "expect": "tên-skill" | null}; null nghĩa là không được gọi skill nào của repo.
Chạy trong một dự án tạm chứa bản sao skills/ và evals/triggers/project/, chỉ nạp cấu hình cấp project, nên
CLAUDE.md, hook và skill cá nhân của máy không ảnh hưởng kết quả. Model chỉ có Skill, Read, Grep, Glob.
Mã thoát: 0 = đạt hết; 1 = có prompt gọi sai; 2 = lỗi đầu vào hoặc có lượt chạy hỏng.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "bin"))
from harness_env import scrub_env  # noqa: E402

IGNORE = shutil.ignore_patterns("__pycache__", ".DS_Store")


def load_matrix(path, skills):
    cases = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(cases, list) or not cases:
        raise ValueError("bảng prompt phải là danh sách không rỗng")
    for i, case in enumerate(cases, 1):
        if not isinstance(case, dict) or not str(case.get("prompt") or "").strip() or "expect" not in case:
            raise ValueError(f"dòng {i}: cần `prompt` và `expect`")
        if case["expect"] is not None and case["expect"] not in skills:
            raise ValueError(f"dòng {i}: không có skill {case['expect']!r}")
    return cases


def parse_stream(stdout, skills):
    """Đọc stream-json: skill của repo được gọi đầu tiên, các tool đã dùng, chi phí, lỗi."""
    out = {"got": None, "tools": [], "cost": 0.0, "listed": [], "error": None}
    result = None
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        if event.get("type") == "system" and event.get("subtype") == "init":
            out["listed"] = event.get("skills") or []
        elif event.get("type") == "assistant":
            for block in (event.get("message") or {}).get("content") or []:
                if block.get("type") != "tool_use":
                    continue
                name = (block.get("input") or {}).get("skill") if block.get("name") == "Skill" else None
                out["tools"].append(f"Skill:{name}" if name else block.get("name"))
                if name in skills and out["got"] is None:
                    out["got"] = name
        elif event.get("type") == "result":
            result = event
    if result is None:
        out["error"] = "không có kết quả cuối"
    else:
        out["cost"] = result.get("total_cost_usd") or 0.0
        # Hết số lượt là bình thường: phép đo chỉ cần biết skill nào được gọi.
        if result.get("is_error") and result.get("subtype") != "error_max_turns":
            out["error"] = str(result.get("result") or result.get("subtype"))[:200]
    return out


def build_lab(lab, skills_dir):
    shutil.copytree(ROOT / "evals/triggers/project", lab, ignore=IGNORE, dirs_exist_ok=True)
    shutil.copytree(skills_dir, lab / ".claude/skills", ignore=IGNORE)
    overrides = json.loads((ROOT / "profiles/default/settings.json").read_text(encoding="utf-8")).get("skillOverrides", {})
    (lab / ".claude/settings.json").write_text(json.dumps({"skillOverrides": overrides}), encoding="utf-8")


def run_case(case, lab, args, skills):
    cmd = ["claude", "-p", "--model", args.model, "--max-turns", str(args.max_turns), "--setting-sources", "project",
           "--strict-mcp-config", "--no-session-persistence", "--permission-mode", "dontAsk", "--max-budget-usd", "0.25",
           "--output-format", "stream-json", "--verbose", "--tools", "Skill,Read,Grep,Glob",
           "--allowedTools", "Skill,Read,Grep,Glob"]
    try:
        # Prompt đi qua stdin: --tools nhận nhiều giá trị nên sẽ nuốt prompt đặt sau nó.
        res = subprocess.run(cmd, input=case["prompt"], capture_output=True, text=True, cwd=lab, env=scrub_env(),
                             timeout=args.timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        out = parse_stream("", skills)
        out["error"] = type(exc).__name__
    else:
        out = parse_stream(res.stdout, skills)
        if out["error"] and res.stderr.strip():
            out["error"] += f" | {res.stderr.strip()[-200:]}"
        if not out["error"] and case["expect"] and case["expect"] not in out["listed"]:
            out["error"] = "skill không có trong danh sách của phiên"
    out["status"] = "ERROR" if out["error"] else ("PASS" if out["got"] == case["expect"] else "FAIL")
    return {**case, **out}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("matrix")
    ap.add_argument("--model", default="haiku")
    ap.add_argument("--max-turns", type=int, default=3)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", help="chỉ chạy prompt chứa chuỗi này")
    ap.add_argument("--skills-dir", type=Path, default=ROOT / "skills")
    ap.add_argument("--json", dest="json_out", type=Path, help="ghi kết quả đầy đủ ra file")
    args = ap.parse_args(argv)
    skills = {p.parent.name for p in args.skills_dir.glob("*/SKILL.md")}
    try:
        cases = load_matrix(args.matrix, skills)
    except (OSError, ValueError) as exc:
        print(f"lỗi: {exc}", file=sys.stderr)
        return 2
    cases = [c for c in cases if not args.only or args.only in c["prompt"]]
    if not cases:
        print("lỗi: không có prompt nào khớp --only", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix="skill-trigger-") as tmp:
        lab = Path(tmp).resolve()
        build_lab(lab, args.skills_dir)
        # Lượt đầu chạy riêng để các lượt sau dùng lại prompt cache.
        rows = [run_case(cases[0], lab, args, skills)]
        with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            rows += pool.map(lambda c: run_case(c, lab, args, skills), cases[1:])
    for r in rows:
        print(f"{r['status']:5} cần={r['expect']} gọi={r['got']} [{', '.join(map(str, r['tools']))}] {r['prompt']}"
              + (f"  LỖI: {r['error']}" if r["error"] else ""))
    n = {s: sum(r["status"] == s for r in rows) for s in ("PASS", "FAIL", "ERROR")}
    print(f"\nTỔNG ({args.model}): {n['PASS']}/{len(rows)} đạt · {n['FAIL']} sai · {n['ERROR']} hỏng · "
          f"${sum(r['cost'] for r in rows):.3f}")
    if args.json_out:
        args.json_out.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 2 if n["ERROR"] else 1 if n["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
