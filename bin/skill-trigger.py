#!/usr/bin/env python3
"""Đo xem model có tự gọi đúng skill không, bằng một bảng prompt. GỌI MODEL THẬT, có tốn quota.

  skill-trigger.py evals/triggers/pairs.json [--model haiku] [--runs N] [--split dev|holdout] [--only CHUỖI] [--json FILE]

Mỗi dòng của bảng: {"prompt": "...", "expect": "tên-skill" | null, "split": "dev" | "holdout"}; null nghĩa là không được
gọi skill nào của repo, thiếu `split` là dev. Sửa description theo prompt dev; prompt holdout chỉ để chấm bản đã sửa,
đừng sửa description theo từng câu holdout.
Mỗi prompt chạy N lượt độc lập (số lần gọi model = số prompt × N). Precision = gọi đúng / số lượt có gọi skill;
recall = gọi đúng / số lượt cần gọi skill. Lượt hỏng không tính vào hai tỉ lệ này. --json ghi từng lượt.
Kết quả dao động mạnh: cùng một prompt từng cho 3/3 rồi 0/3, chạy 20 lượt được 7. Muốn so hai bản description thì
dùng --only với khoảng 10 lượt mỗi prompt.
Chạy trong một dự án tạm chứa bản sao skills/ và evals/triggers/project/, chỉ nạp cấu hình cấp project, nên
CLAUDE.md, hook và skill cá nhân của máy không ảnh hưởng kết quả. Model chỉ có Skill, Read, Grep, Glob.
Mã thoát: 0 = mọi lượt đều đạt; 1 = có lượt gọi sai; 2 = lỗi đầu vào hoặc có lượt chạy hỏng.
"""
import argparse
from collections import Counter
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

SPLITS = ("dev", "holdout")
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
        if case.setdefault("split", "dev") not in SPLITS:
            raise ValueError(f"dòng {i}: `split` phải là dev hoặc holdout")
    prompts = Counter(case["prompt"].strip() for case in cases)
    if len(prompts) != len(cases):
        raise ValueError(f"prompt bị lặp: {prompts.most_common(1)[0][0]!r}")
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


def score(rows):
    """Đếm thô theo từng skill. Gọi nhầm A thành B là một lượt sót của A và một lượt gọi thừa của B."""
    stats = {}
    for r in rows:
        if r["status"] == "ERROR":
            continue
        for name in {r["expect"], r["got"]} - {None}:
            s = stats.setdefault(name, Counter())
            s["called"] += r["got"] == name
            s["needed"] += r["expect"] == name
            s["correct"] += r["got"] == r["expect"]
    return stats


def ratio(part, whole):
    return f"{part}/{whole} ({part / whole:.0%})" if whole else f"{part}/{whole} (—)"


def report(rows, runs):
    for start in range(0, len(rows), runs):
        group = rows[start:start + runs]
        case, n = group[0], Counter(r["status"] for r in group)
        status = "ERROR" if n["ERROR"] else "PASS" if n["PASS"] == runs else "FAIL" if n["FAIL"] == runs else "FLAKY"
        got = ", ".join(f"{name}×{k}" for name, k in Counter(str(r["got"]) for r in group if not r["error"]).most_common())
        print(f"{status:5} {n['PASS']}/{runs} [{case['split']}] cần={case['expect']} gọi={got or '—'} {case['prompt']}")
        for error in sorted({r["error"] for r in group if r["error"]}):
            print(f"      LỖI: {error}")
    print("\nTheo skill (precision · recall):")
    for name, s in sorted(score(rows).items()):
        print(f"  {name}: {ratio(s['correct'], s['called'])} · {ratio(s['correct'], s['needed'])}")
    print("\nTheo nhóm prompt:")
    for split in SPLITS:
        part = [r for r in rows if r["split"] == split and r["status"] != "ERROR"]
        if part:
            total = sum(score(part).values(), Counter())
            quiet = [r for r in part if r["expect"] is None]
            print(f"  {split}: precision {ratio(total['correct'], total['called'])} · "
                  f"recall {ratio(total['correct'], total['needed'])} · "
                  f"gọi thừa khi không cần {ratio(sum(r['got'] is not None for r in quiet), len(quiet))}")


def positive_int(text):
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("phải từ 1 trở lên")
    return value


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("matrix")
    ap.add_argument("--model", default="haiku")
    ap.add_argument("--runs", type=positive_int, default=1, help="số lượt chạy mỗi prompt (mặc định 1)")
    ap.add_argument("--split", choices=SPLITS, help="chỉ chạy một nhóm prompt")
    ap.add_argument("--max-turns", type=int, default=3)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--jobs", type=int, default=8)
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
    cases = [c for c in cases if (not args.only or args.only in c["prompt"]) and args.split in (None, c["split"])]
    if not cases:
        print("lỗi: không có prompt nào khớp --only/--split", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix="skill-trigger-") as tmp:
        lab = Path(tmp).resolve()
        build_lab(lab, args.skills_dir)
        # Lượt đầu chạy riêng để các lượt sau dùng lại prompt cache.
        jobs = [{**c, "run": i} for c in cases for i in range(1, args.runs + 1)]
        rows = [run_case(jobs[0], lab, args, skills)]
        with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            rows += pool.map(lambda c: run_case(c, lab, args, skills), jobs[1:])
    report(rows, args.runs)
    n = {s: sum(r["status"] == s for r in rows) for s in ("PASS", "FAIL", "ERROR")}
    print(f"\nTỔNG ({args.model}): {n['PASS']}/{len(rows)} lượt đạt · {n['FAIL']} sai · {n['ERROR']} hỏng · "
          f"${sum(r['cost'] for r in rows):.3f}")
    if args.json_out:
        args.json_out.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 2 if n["ERROR"] else 1 if n["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
