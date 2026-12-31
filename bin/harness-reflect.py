#!/usr/bin/env python3
"""harness-reflect — phản hồi BỊ ĐỘNG từ log vận hành (0 token, stdlib-only, read-only).

Biến log có sẵn thành tín hiệu ngắn gọn để CON NGƯỜI rà soát policy.yaml / skill-hints.json:
  <dự án>/.claude/audit/audit.jsonl      R4 — tool-call đã chạy
  <dự án>/.claude/audit/decisions.jsonl  lần chặn layer session (rule, subject đã che secret)
  ~/.claude/skill-hint.log               toàn máy — skill đã được gợi ý (override: --skill-hint-log / SKILL_HINT_LOG)
  policy.yaml                            danh sách rule (cần pyyaml; thiếu → hạ cấp, vẫn đọc log)

Báo cáo: trigger skill-hint nhiễu · rule blocking 0 lần khớp · mẫu lệnh bị chặn lặp lại · tần suất tool/tệp.
Tuyệt đối read-only: không ghi file nào (kể cả .pyc), không gọi mạng/LLM/subprocess. Mọi chuỗi lệnh đi qua
harness_audit.redact() trước khi gom nhóm/in. Giới hạn phép đo luôn in kèm (xem LIMITATIONS).

Usage:
  harness-reflect.py [--project DIR ...] [--discover DIR ...] [--days N] [--skill-hint-log PATH]
                     [--claude-state PATH] [--policy PATH] [--top N] [--json]
                     [--workflow PATH ...] [--workflow-days N] [--transcripts DIR] [--skills-dir DIR] [--settings PATH]
--workflow: tệp/thư mục Markdown mô tả workflow; báo skill có tên trong đó mà bị chặn tự gọi hoặc 0 lượt gọi thật.
Exit: 0 chạy bình thường (kể cả thiếu log) · 2 lỗi tham số
"""
import sys

sys.dont_write_bytecode = True   # read-only tuyệt đối: không sinh bin/__pycache__ khi import harness_audit

import argparse
import collections
import datetime
import json
import os
import re
import shlex

try:
    import yaml
except ImportError:
    yaml = None

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
try:
    import harness_audit as HA
    redact = HA.redact
except Exception:   # biên: thiếu harness_audit → không bao giờ in nguyên văn lệnh
    HA = None

    def redact(text):
        return "[không che được secret — bỏ nội dung]" if text else text

import transcript_scan as TS

SCHEMA_VERSION = 1
WRITE_TOOLS = ("Write", "Edit", "MultiEdit")
CONTENT_KINDS = {"deny_write", "require_section", "forbid_root", "require_frontmatter", "conditional_require"}
INSTALLED_REL = os.path.join("harness", "poc-vendor-neutral")
SKIP_DIRS = ("node_modules", "vendor", "__pycache__")
EXAMPLE_LEN = 160
# Ngưỡng trigger nhiễu skill-hint (đã chốt trong PLAN mục 3.1)
DOM_MIN_COUNT, DOM_MIN_TOTAL, DOM_MIN_SHARE = 5, 10, 30.0
BROAD_MIN_COUNT, BROAD_MIN_SHARE = 5, 60.0
BURST_MIN_COUNT, BURST_WINDOW_S = 3, 3600

LIMITATIONS = [
    "skill-hint.log là log toàn máy và chỉ ghi sự kiện đã gợi ý; lượt dùng lấy từ skillUsage trong ~/.claude.json (Claude Code tự ghi, không có trong tài liệu nên có thể đổi), chỉ có tổng tích luỹ và lần cuối — không suy ra được tỷ lệ gợi ý dẫn tới dùng.",
    "audit.jsonl (R4) chỉ ghi Write/Edit/MultiEdit/Bash ở Claude Code (Bash chỉ có từ sau 2026-11-04 và có thể tắt bằng HARNESS_AUDIT_NO_BASH=1); không ghi Read/Grep/Skill/MCP.",
    "decisions.jsonl chỉ ghi các lần chặn layer session của Claude Code và Codex (tắt được bằng HARNESS_NO_DECISIONS=1); Codex (codex-hook.py) cũng ghi vào cùng file này khi chặn R20/R22, còn vi phạm ở layer repo/CI không nằm ở đây.",
    "Rule 0 lần khớp trong cửa sổ thống kê không tự động có nghĩa là rule thừa (có thể agent tuân thủ tốt, rule optional không khớp loại repo, hoặc thiếu dữ liệu log).",
    "Mọi lệnh Bash đều được che secret theo mẫu (harness_audit.redact); che theo mẫu không bảo đảm tuyệt đối với secret dạng tự do.",
]


# ───────────────────────── thời gian ─────────────────────────

def local_tz():
    return datetime.datetime.now().astimezone().tzinfo


def parse_ts(value):
    """int/float epoch (s hoặc ms) hoặc chuỗi ISO-8601 → datetime aware; không hiểu → None."""
    try:
        if isinstance(value, bool) or value is None:
            return None
        if isinstance(value, (int, float)):
            v = float(value)
            if v != v or v in (float("inf"), float("-inf")):
                return None
            if v > 1e12:
                v /= 1000.0
            return datetime.datetime.fromtimestamp(v, datetime.timezone.utc)
        if isinstance(value, str):
            s = value.strip()
            if not s:
                return None
            if s.endswith(("Z", "z")):
                s = s[:-1] + "+00:00"
            dt = datetime.datetime.fromisoformat(s)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=local_tz())
            return dt
    except (ValueError, OverflowError, OSError):
        return None
    return None


def iso(dt):
    return dt.astimezone().isoformat(timespec="seconds") if dt else None


# ───────────────────────── đọc log (read-only) ─────────────────────────

def read_records(path, warnings, label):
    """→ (exists, total_lines, malformed, [dict]). Dòng hỏng / không phải dict → malformed."""
    if not os.path.isfile(path):
        return False, 0, 0, []
    recs, total, bad = [], 0, 0
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                total += 1
                try:
                    obj = json.loads(line)
                except ValueError:
                    bad += 1
                    continue
                if isinstance(obj, dict):
                    recs.append(obj)
                else:
                    bad += 1
    except OSError as e:
        warnings.append(f"{label}: không đọc được ({type(e).__name__}).")
        return False, 0, 0, []
    return True, total, bad, recs


def window_filter(recs, cutoff):
    """→ (kept[(dt|None, rec)], bad_ts, skipped_bad_ts). cutoff None = mọi thời điểm."""
    kept, bad, skipped = [], 0, 0
    for r in recs:
        dt = parse_ts(r.get("ts"))
        if dt is None:
            bad += 1
            if cutoff is not None:
                skipped += 1
                continue
        elif cutoff is not None and dt < cutoff:
            continue
        kept.append((dt, r))
    return kept, bad, skipped


# ───────────────────────── chọn dự án ─────────────────────────

def norm(p):
    return os.path.realpath(os.path.expanduser(p))


def is_project(dp):
    if os.path.isfile(os.path.join(dp, INSTALLED_REL, "policy.yaml")):
        return True
    ad = os.path.join(dp, ".claude", "audit")
    return os.path.isfile(os.path.join(ad, "audit.jsonl")) or os.path.isfile(os.path.join(ad, "decisions.jsonl"))


def discover(top, depth=4):
    found = []
    top = norm(top)
    if not os.path.isdir(top):
        return found
    base = top.rstrip(os.sep).count(os.sep)
    for dp, dns, _ in os.walk(top):
        if dp.count(os.sep) - base >= depth:
            dns[:] = []
        dns[:] = sorted(d for d in dns if not d.startswith(".") and d not in SKIP_DIRS)
        if is_project(dp):
            found.append(dp)
    return found


def project_labels(paths):
    names = [os.path.basename(p.rstrip(os.sep)) or p for p in paths]
    dup = {n for n, c in collections.Counter(names).items() if c > 1}
    return [p if n in dup else n for p, n in zip(paths, names)]


# ───────────────────────── policy ─────────────────────────

def classify_policy(policy):
    """dict policy → (session_blocking{id: info}, repo_only_count, non_blocking_count, all_ids{id: name})."""
    session, repo_only, other, ids = {}, 0, 0, {}
    rules = policy.get("rules") if isinstance(policy, dict) else None
    if not isinstance(rules, dict):
        return session, 0, 0, ids
    for key, r in rules.items():
        if not isinstance(r, dict):
            continue
        rid = str(r.get("id") or key)
        ids[rid] = str(r.get("name") or key)
        enforce = r.get("enforce_at") or []
        if isinstance(enforce, str):
            enforce = [enforce]
        kind = r.get("kind")
        if "session" in enforce and (kind in CONTENT_KINDS or (kind == "hook_event" and r.get("blocking") is True)):
            session[rid] = {"id": rid, "name": ids[rid], "optional": bool(r.get("optional"))}
        elif enforce and set(enforce) == {"repo"} and kind in CONTENT_KINDS:
            repo_only += 1
        else:
            other += 1
    return session, repo_only, other, ids


def load_policy(path, warnings):
    """→ (status, policy|None)."""
    if yaml is None:
        warnings.append("Thiếu pyyaml: bỏ qua đối chiếu policy.yaml (degraded_no_pyyaml); log vẫn được đọc đầy đủ.")
        return "degraded_no_pyyaml", None
    if not os.path.isfile(path):
        warnings.append(f"Không tìm thấy policy: {path}")
        return "missing", None
    try:
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except Exception as e:
        warnings.append(f"policy không parse được ({type(e).__name__}): {path}")
        return "invalid", None
    if not isinstance(data, dict) or not isinstance(data.get("rules"), dict):
        warnings.append(f"policy không có mục rules hợp lệ: {path}")
        return "invalid", None
    return "loaded", data


# ───────────────────────── chuẩn hoá chuỗi ─────────────────────────

def clean(text, limit=EXAMPLE_LEN):
    """redact → bỏ xuống dòng → cắt ngắn."""
    s = redact("" if text is None else str(text)) or ""
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= limit else s[:limit] + "…"


_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_WRAPPERS = ("env", "sudo", "time", "command", "nohup")


def command_tokens(cmd):
    try:
        toks = shlex.split(cmd)
    except ValueError:
        toks = cmd.split()
    while toks:
        t = toks[0]
        if _ASSIGN.match(t) or t in _WRAPPERS or (t.startswith("-") and len(toks) > 1):
            toks.pop(0)
            continue
        break
    return toks


def bash_head(cmd):
    toks = command_tokens(clean(cmd, 4000))
    return os.path.basename(toks[0]) if toks else ""


def r22_pattern(subject):
    toks = command_tokens(subject)
    if not toks:
        return "(rỗng)"
    h = os.path.basename(toks[0])
    rest = toks[1:]
    low = subject.lower()
    if h in ("xdg-open", "gnome-open", "sensible-browser", "x-www-browser"):
        return h
    if h.startswith("python") and "webbrowser" in low:
        return "python -m webbrowser"
    if h == "osascript" and "open location" in low:
        return "osascript open location"
    if h == "open":
        if rest and rest[0] == "-a":
            return "open -a <browser>"
        if rest and rest[0] == "-b":
            return "open -b <bundle>"
        arg = next((a for a in rest if not a.startswith("-")), "")
        if re.match(r"https?://", arg, re.I):
            return "open <url>"
        if re.search(r"\.html?$", arg, re.I):
            return "open <html-file>"
        return "open"
    return h or clean(subject, 60)


_R20_REASONS = (
    ("thiếu YAML frontmatter", "thiếu YAML frontmatter"),
    ("không parse được", "frontmatter không parse được"),
    ("thiếu/rỗng", "frontmatter thiếu/rỗng trường"),
    ("entity_type", "entity_type không hợp lệ"),
    ("body", "body markdown trống"),
)


def r20_reason(match):
    m = match or ""
    for needle, label in _R20_REASONS:
        if needle in m:
            return label
    return "khác"


def rel_path(p, root):
    p = (p or "").replace("\\", "/")
    if not p:
        return p
    try:
        if os.path.isabs(p):
            rp = os.path.normpath(p)
            rr = os.path.realpath(root)
            rp_real = os.path.realpath(rp)
            for base, cand in ((root, rp), (rr, rp), (rr, rp_real)):
                base = os.path.normpath(base)
                if cand == base or cand.startswith(base + os.sep):
                    return os.path.relpath(cand, base).replace(os.sep, "/")
            return rp.replace(os.sep, "/")
        return os.path.normpath(p).replace(os.sep, "/")
    except ValueError:
        return p


def pct(n, d):
    return round(100.0 * n / d, 1) if d else 0.0


# ───────────────────────── lượt dùng skill ─────────────────────────

def claude_state_path(arg):
    cfg = os.environ.get("CLAUDE_CONFIG_DIR")
    default = os.path.join(cfg, ".claude.json") if cfg else "~/.claude.json"
    return os.path.abspath(os.path.expanduser(arg or default))


def load_skill_usage(path):
    """→ (status, {skill: (số lượt, lần cuối) | None}). None = mục có mặt nhưng không đọc được.
    Chỉ trả khoá skillUsage: file này còn chứa thông tin tài khoản, không được đưa vào báo cáo."""
    if not os.path.isfile(path):
        return "missing", {}
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return "invalid", {}
    usage = raw.get("skillUsage") if isinstance(raw, dict) else None
    if not isinstance(usage, dict):
        return "unavailable", {}
    out = {}
    for name, rec in usage.items():
        n = rec.get("usageCount") if isinstance(rec, dict) else None
        last = parse_ts(rec.get("lastUsedAt")) if isinstance(rec, dict) else None
        ok = isinstance(n, int) and not isinstance(n, bool) and n >= 0 and last is not None
        out[name] = (n, last) if ok else None
    return "loaded", out


def attach_usage(hints, entries, status, usage):
    """Gắn lượt dùng vào từng dòng by_skill; trả các skill gợi ý nhiều mà chưa dùng từ gợi ý đầu tiên trong cửa sổ."""
    first, counts = {}, collections.Counter(s for _, s, _ in entries)
    for dt, s, _ in entries:
        if dt is not None and (s not in first or dt < first[s]):
            first[s] = dt

    def lookup(s):
        """→ (số lượt, lần cuối, đã dùng từ gợi ý đầu); None = không rõ."""
        rec = usage.get(s, (0, None)) if status == "loaded" else None
        if rec is None or s not in first:
            return None, None, None
        return rec[0], rec[1], rec[1] is not None and rec[1] >= first[s]

    for e in hints["by_skill"]:
        n, last, used = lookup(e["skill"])
        e.update({"lifetime_uses": n, "last_used": iso(last), "used_since_first_hint": used})
    found = []
    for s, c in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        n, last, used = lookup(s)
        if c >= DOM_MIN_COUNT and used is False:
            found.append({"skill": s, "count": c, "lifetime_uses": n, "last_used": iso(last)})
    return found


# ───────────────────────── skill trong workflow ─────────────────────────

BLOCKING_OVERRIDES = ("off", "user-invocable-only")
MANUAL_RE = re.compile(r"^disable-model-invocation:\s*true\s*$", re.M)


def workflow_skills(paths, skills_dir, warnings):
    """Tên trong dấu `...` của tài liệu workflow mà trùng một skill đã cài → {skill: gọi_tay_theo_thiết_kế}."""
    names = set()
    for p in map(norm, paths):
        docs = [p] if os.path.isfile(p) else [os.path.join(b, f) for b, _, fs in os.walk(p) for f in fs if f.endswith(".md")]
        if not docs:
            warnings.append(f"--workflow: không có tài liệu Markdown: {p}")
        for d in docs:
            try:
                with open(d, encoding="utf-8", errors="replace") as f:
                    names.update(re.findall(r"`/?([a-z0-9][a-z0-9_-]*)`", f.read()))
            except OSError as e:
                warnings.append(f"--workflow: không đọc được {d} ({type(e).__name__}).")
    out = {}
    for n in sorted(names):
        try:
            with open(os.path.join(skills_dir, n, "SKILL.md"), encoding="utf-8", errors="replace") as f:
                parts = f.read().split("---", 2)
        except OSError:
            continue
        out[n] = bool(len(parts) > 2 and MANUAL_RE.search(parts[1]))
    return out


def analyse_workflow(args, cutoff, warnings):
    """Đếm lượt gọi thật trong transcript. Không dùng skillUsage: các lần đo skill-trigger làm tăng bộ đếm đó."""
    skills = workflow_skills(args.workflow, norm(args.skills_dir), warnings)
    overrides = {}
    try:
        with open(norm(args.settings), encoding="utf-8") as f:
            overrides = dict(json.load(f).get("skillOverrides") or {})
    except (OSError, ValueError, AttributeError, TypeError) as e:
        warnings.append(f"--settings: không đọc được skillOverrides ({type(e).__name__}).")
    root = norm(args.transcripts)
    paths = TS.files(root, cutoff.timestamp() if cutoff else None)
    if not paths:
        warnings.append(f"Không có transcript trong cửa sổ: {root}")
    calls, last, seen = collections.Counter(), {}, set()
    for p in paths:
        for _, rec in TS.records(p, ('"Skill"', "<command-name>")):
            dt = parse_ts(rec.get("timestamp"))
            uid = rec.get("uuid")
            if (cutoff and (dt is None or dt < cutoff)) or (uid and uid in seen):
                continue
            seen.add(uid)
            for name, how in TS.skill_calls(rec):
                if name in skills:
                    calls[name, how] += 1
                    if dt and (name not in last or dt > last[name]):
                        last[name] = dt
    rows = []
    for n, manual in skills.items():
        ov = overrides.get(n)
        auto, typed = calls[n, "auto"], calls[n, "typed"]
        if ov in BLOCKING_OVERRIDES:
            state = "blocked"
        elif manual:
            state = "manual"
        else:
            state = "on"
        rows.append({"skill": n, "state": state, "override": ov, "auto_calls": auto, "typed_calls": typed,
                     "last_used": iso(last.get(n))})
    return {"days": args.workflow_days, "transcripts": len(paths), "skills": rows}


def workflow_findings(wf, days):
    if not wf or not wf["transcripts"]:
        return []
    unused = [r for r in wf["skills"] if not r["auto_calls"] and not r["typed_calls"]]
    out = []
    for state, sev, cat, text in (
            ("blocked", "WARN", "workflow_skill_blocked", "bị skillOverrides chặn tự gọi và 0 lượt gọi tay"),
            ("on", "WARN", "workflow_skill_unused", "được phép tự gọi nhưng 0 lượt"),
            ("manual", "INFO", "workflow_skill_manual_unused", "chỉ gọi tay theo thiết kế và 0 lượt")):
        names = [r["skill"] for r in unused if r["state"] == state]
        if names:
            out.append({"severity": sev, "category": cat, "skills": names,
                        "message": f"{len(names)} skill trong workflow {text} trong {window_text(days)}: {', '.join(names)}."})
    return out


# ───────────────────────── skill-hint ─────────────────────────

def analyse_skill_hints(entries, top):
    """entries: [(dt, skill, phrase)] → dict."""
    total = len(entries)
    by_skill = collections.Counter(s for _, s, _ in entries)
    by_pair = collections.Counter((s, p) for _, s, p in entries)
    phrases = {p for _, _, p in entries}
    out = {"total": total, "unique_skills": len(by_skill), "unique_phrases": len(phrases),
           "by_skill": [], "by_phrase": [], "noisy_triggers": []}
    top_phr = collections.defaultdict(list)
    for (s, p), c in sorted(by_pair.items(), key=lambda kv: (-kv[1], kv[0])):
        top_phr[s].append((p, c))
    for s, c in sorted(by_skill.items(), key=lambda kv: (-kv[1], kv[0]))[:top]:
        out["by_skill"].append({"skill": s, "count": c, "share_pct": pct(c, total),
                                "top_phrases": [p for p, _ in top_phr[s][:3]]})
    for (s, p), c in sorted(by_pair.items(), key=lambda kv: (-kv[1], kv[0]))[:top]:
        out["by_phrase"].append({"skill": s, "phrase": p, "count": c,
                                 "share_of_skill_pct": pct(c, by_skill[s])})

    times = collections.defaultdict(list)
    for dt, s, p in entries:
        if dt is not None:
            times[s].append((dt.timestamp(), p))
    burst = {}
    for s, lst in times.items():
        lst.sort()
        best, best_i, lo = 0, (0, 0), 0
        for hi in range(len(lst)):
            while lst[hi][0] - lst[lo][0] > BURST_WINDOW_S:
                lo += 1
            if hi - lo + 1 > best:
                best, best_i = hi - lo + 1, (lo, hi)
        if best:
            ph = collections.Counter(p for _, p in lst[best_i[0]:best_i[1] + 1])
            burst[s] = (best, sorted(ph.items(), key=lambda kv: (-kv[1], kv[0]))[0][0])
    max1h = {s: v[0] for s, v in burst.items()}

    def sug(s):
        return f"Rà lại phrases của '{s}' trong profiles/default/skill-hints.json (hoặc giữ nguyên nếu thực sự hữu ích)."

    noisy = []
    for s, c in by_skill.items():
        share = pct(c, total)
        main_p = top_phr[s][0][0] if top_phr[s] else ""
        if c >= DOM_MIN_COUNT and total >= DOM_MIN_TOTAL and share >= DOM_MIN_SHARE:
            noisy.append({"signal": "dominant_skill", "skill": s, "phrase": main_p, "count": c,
                          "share_pct": share, "max_in_1h": max1h.get(s, 0), "suggestion": sug(s)})
        for p, pc in top_phr[s]:
            if pc >= BROAD_MIN_COUNT and pct(pc, c) >= BROAD_MIN_SHARE:
                noisy.append({"signal": "broad_phrase", "skill": s, "phrase": p, "count": pc,
                              "share_pct": pct(pc, c), "max_in_1h": max1h.get(s, 0), "suggestion": sug(s)})
        if s in burst and burst[s][0] >= BURST_MIN_COUNT:
            noisy.append({"signal": "burst_trigger", "skill": s, "phrase": burst[s][1], "count": c,
                          "share_pct": share, "max_in_1h": burst[s][0], "suggestion": sug(s)})
    order = {"dominant_skill": 0, "broad_phrase": 1, "burst_trigger": 2}
    noisy.sort(key=lambda n: (-n["count"], n["skill"], order[n["signal"]], n["phrase"]))
    out["noisy_triggers"] = noisy
    return out


# ───────────────────────── phân tích chính ─────────────────────────

def analyse(args, now):
    warnings = []
    cutoff = None if args.days == 0 else now - datetime.timedelta(days=args.days)

    # dự án
    paths = [norm(p) for p in args.project]
    discovered_any = bool(args.discover)
    for d in args.discover:
        if not os.path.isdir(norm(d)):
            warnings.append(f"--discover: không phải thư mục: {d}")
        paths.extend(discover(d))
    if not args.project and not args.discover:
        paths = [norm(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())]
    seen, projects = set(), []
    for p in paths:
        if p not in seen:
            seen.add(p)
            projects.append(p)
    if discovered_any and not projects:
        warnings.append("--discover không tìm thấy dự án nào (cần harness/poc-vendor-neutral/policy.yaml hoặc .claude/audit/*.jsonl).")
    labels = project_labels(projects)

    src_projects, audit_all, dec_all = [], [], []   # audit_all: (label, root, dt, rec)
    for p, label in zip(projects, labels):
        info = {"path": p, "name": os.path.basename(p) or p}
        if not os.path.isdir(p):
            warnings.append(f"Dự án không tồn tại: {p}")
        ad = os.path.join(p, ".claude", "audit")
        a_ex, a_tot, a_bad, a_recs = read_records(os.path.join(ad, "audit.jsonl"), warnings, f"{label}/audit.jsonl")
        d_ex, d_tot, d_bad, d_recs = read_records(os.path.join(ad, "decisions.jsonl"), warnings, f"{label}/decisions.jsonl")
        a_keep, a_bt, a_sk = window_filter(a_recs, cutoff)
        d_keep, d_bt, d_sk = window_filter(d_recs, cutoff)
        stamps = [dt for dt, _ in a_keep + d_keep if dt is not None]
        info.update({
            "audit_exists": a_ex, "decisions_exists": d_ex,
            "audit_in_window": len(a_keep), "decisions_in_window": len(d_keep),
            "malformed_lines": a_bad + d_bad, "bad_timestamps": a_bt + d_bt,
            "skipped_bad_timestamp": a_sk + d_sk,
            "first_ts": iso(min(stamps)) if stamps else None,
            "last_ts": iso(max(stamps)) if stamps else None,
        })
        if a_bad + d_bad:
            warnings.append(f"{label}: {a_bad + d_bad} dòng log hỏng/không phải object đã bỏ qua.")
        if a_bt + d_bt:
            warnings.append(f"{label}: {a_bt + d_bt} bản ghi thiếu/hỏng ts" + (" (loại khỏi cửa sổ)." if cutoff else "."))
        src_projects.append(info)
        audit_all += [(label, p, dt, r) for dt, r in a_keep]
        dec_all += [(label, p, dt, r) for dt, r in d_keep]

    # skill-hint
    sh_path = os.path.abspath(os.path.expanduser(
        args.skill_hint_log or os.environ.get("SKILL_HINT_LOG") or "~/.claude/skill-hint.log"))
    s_ex, s_tot, s_bad, s_recs = read_records(sh_path, warnings, "skill-hint.log")
    entries, s_bt, s_sk = [], 0, 0
    kept, s_bt, s_sk = window_filter(s_recs, cutoff)
    for dt, r in kept:
        sk = r.get("skill")
        if not isinstance(sk, str) or not sk:
            s_bad += 1
            continue
        ph = r.get("phrase")
        entries.append((dt, clean(sk, 80), clean(ph if isinstance(ph, str) else "", 80)))
    if not s_ex:
        warnings.append(f"Không có skill-hint.log: {sh_path}")
    if s_bad:
        warnings.append(f"skill-hint.log: {s_bad} dòng hỏng/không hợp lệ đã bỏ qua.")
    if s_bt:
        warnings.append(f"skill-hint.log: {s_bt} bản ghi thiếu/hỏng ts" + (" (loại khỏi cửa sổ)." if cutoff else "."))
    hints = analyse_skill_hints(entries, args.top)
    usage_path = claude_state_path(args.claude_state)
    usage_status, usage = load_skill_usage(usage_path)
    unused_hints = attach_usage(hints, entries, usage_status, usage)

    wf_cutoff = None if args.workflow_days == 0 else now - datetime.timedelta(days=args.workflow_days)
    workflow = analyse_workflow(args, wf_cutoff, warnings) if args.workflow else None

    # policy
    policy_path = os.path.abspath(os.path.expanduser(args.policy or os.path.join(HERE, "..", "policy.yaml")))
    status, policy = load_policy(policy_path, warnings)

    # decisions bị chặn
    blocks = [(l, p, dt, r) for l, p, dt, r in dec_all if r.get("verdict") in ("block", "", None)]
    rule_hits = collections.defaultdict(lambda: {"hits": 0, "projects": set(), "last": None, "name": ""})
    for l, p, dt, r in blocks:
        rid = clean(r.get("rule") or "?", 40)
        h = rule_hits[rid]
        h["hits"] += 1
        h["projects"].add(l)
        if r.get("name") and not h["name"]:
            h["name"] = clean(r.get("name"), 80)
        if dt is not None and (h["last"] is None or dt > h["last"]):
            h["last"] = dt

    audit_events, decision_events = len(audit_all), len(dec_all)
    pr = {"status": status, "total_rules": None, "non_blocking_count": None, "repo_only_blocking_count": None,
          "active_blocking_rules": [], "zero_hit_blocking_rules": [], "unlisted_rules_in_logs": []}
    if policy is not None:
        session, repo_only, other, ids = classify_policy(policy)
        pr.update(total_rules=len(ids), non_blocking_count=other, repo_only_blocking_count=repo_only)
        for rid, info in sorted(session.items()):
            h = rule_hits.get(rid)
            if h:
                pr["active_blocking_rules"].append({
                    "id": rid, "name": info["name"], "optional": info["optional"], "hits": h["hits"],
                    "projects_affected": len(h["projects"]), "last_seen": iso(h["last"])})
            else:
                if audit_events == 0 and decision_events == 0:
                    a = "insufficient_data"
                elif info["optional"]:
                    a = "optional_zero_hits"
                else:
                    a = "zero_hits"
                pr["zero_hit_blocking_rules"].append({"id": rid, "name": info["name"],
                                                      "optional": info["optional"], "assessment": a})
        pr["unlisted_rules_in_logs"] = sorted(r for r in rule_hits if r not in ids)
    else:
        for rid, h in sorted(rule_hits.items()):
            pr["active_blocking_rules"].append({
                "id": rid, "name": h["name"], "optional": None, "hits": h["hits"],
                "projects_affected": len(h["projects"]), "last_seen": iso(h["last"])})
    pr["active_blocking_rules"].sort(key=lambda x: (-x["hits"], x["id"]))

    # mẫu bị chặn lặp lại
    groups = {}
    for l, p, dt, r in blocks:
        rid = clean(r.get("rule") or "?", 40)
        tool = clean(r.get("tool") or "?", 40)
        subj = clean(r.get("subject"))
        name = clean(r.get("name"), 80) if r.get("name") else rule_hits[rid]["name"]
        if rid == "R22" or name == "orca-browser-only":
            pattern, ex = r22_pattern(subj), subj
        elif rid == "R20" or name == "self-docs-canonical":
            pattern, ex = r20_reason(clean(r.get("match"), 400)), rel_path(subj, p)
        elif tool in WRITE_TOOLS:
            ex = rel_path(subj, p)
            pattern = ex
        else:
            pattern, ex = subj, subj
        g = groups.setdefault((rid, pattern), {
            "rule": rid, "name": name, "tools": set(), "pattern": pattern, "count": 0,
            "subjects": set(), "projects": set(), "examples": []})
        g["count"] += 1
        g["tools"].add(tool)
        g["subjects"].add(ex)
        g["projects"].add(l)
        if ex not in g["examples"] and len(g["examples"]) < 3:
            g["examples"].append(ex)
    blocked = sorted(groups.values(), key=lambda g: (-g["count"], g["rule"], g["pattern"]))
    blocked_out = [{"rule": g["rule"], "name": g["name"], "tool": "/".join(sorted(g["tools"])), "pattern": g["pattern"],
                    "count": g["count"], "unique_subjects": len(g["subjects"]),
                    "projects_affected": len(g["projects"]), "examples": g["examples"]}
                   for g in blocked[:args.top]]

    # tool activity
    by_tool = collections.Counter(clean(r.get("tool") or "?", 40) for _, _, _, r in audit_all)
    files = {}
    heads = collections.Counter()
    multi = len(projects) > 1
    for l, p, dt, r in audit_all:
        tool = clean(r.get("tool") or "?", 40)
        if tool in WRITE_TOOLS and isinstance(r.get("path"), str) and r["path"]:
            rp = rel_path(clean(r["path"], 1000), p)
            f = files.setdefault((l if multi else "", rp), {"project": l, "path": rp, "count": 0, "by_tool": collections.Counter()})
            f["count"] += 1
            f["by_tool"][tool] += 1
        elif tool == "Bash" and isinstance(r.get("cmd"), str):
            h = bash_head(r["cmd"])
            if h:
                heads[h] += 1
    top_files = sorted(files.values(), key=lambda f: (-f["count"], f["project"], f["path"]))[:args.top]
    activity = {
        "total": audit_events,
        "by_tool": [{"tool": t, "count": c, "share_pct": pct(c, audit_events)}
                    for t, c in sorted(by_tool.items(), key=lambda kv: (-kv[1], kv[0]))[:args.top]],
        "top_files": [{"project": f["project"], "path": f["path"], "count": f["count"],
                       "by_tool": dict(sorted(f["by_tool"].items()))} for f in top_files],
        "top_bash_heads": [{"head": h, "count": c}
                           for h, c in sorted(heads.items(), key=lambda kv: (-kv[1], kv[0]))[:args.top]],
    }

    # findings
    findings = workflow_findings(workflow, args.workflow_days)
    by_sk = {}
    for n in hints["noisy_triggers"]:
        by_sk.setdefault(n["skill"], []).append(n)
    for s, ns in sorted(by_sk.items(), key=lambda kv: (-kv[1][0]["count"], kv[0])):
        sigs = ", ".join(n["signal"] for n in ns)
        c = next((e["count"] for e in hints["by_skill"] if e["skill"] == s), ns[0]["count"])
        findings.append({"severity": "WARN", "category": "skill_hint_noise",
                         "message": f"skill-hint '{s}' {c}/{hints['total']} gợi ý ({pct(c, hints['total'])}%), cụm chính '{ns[0]['phrase']}', tối đa {max(n['max_in_1h'] for n in ns)} lần/1h ({sigs})."})
    for u in unused_hints:
        past = f"{u['lifetime_uses']} lượt, lần cuối {u['last_used'][:10]}" if u["last_used"] else "chưa từng dùng"
        findings.append({"severity": "WARN", "category": "skill_hint_unused",
                         "message": f"skill-hint '{u['skill']}' gợi ý {u['count']} lần nhưng chưa được dùng kể từ gợi ý đầu tiên trong {window_text(args.days)} ({past})."})
    for z in pr["zero_hit_blocking_rules"]:
        sev = "WARN" if z["assessment"] == "zero_hits" else "INFO"
        opt = ", optional" if z["optional"] else ""
        findings.append({"severity": sev, "category": "zero_hit_rule",
                         "message": f"Rule {z['id']} ({z['name']}{opt}) có 0 lần chặn trong {window_text(args.days)} ({z['assessment']})."})
    for g in blocked:
        if g["count"] >= 2:
            findings.append({"severity": "WARN", "category": "repeated_block",
                             "message": f"{g['rule']} chặn lặp {g['count']} lần mẫu '{g['pattern']}'."})
    if pr["unlisted_rules_in_logs"]:
        findings.append({"severity": "INFO", "category": "unlisted_rule",
                         "message": "Rule có trong decisions.jsonl nhưng không có trong policy.yaml hiện tại: " + ", ".join(pr["unlisted_rules_in_logs"]) + "."})

    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": iso(now),
        "window": {"days": args.days, "all_time": cutoff is None, "since": iso(cutoff), "until": iso(now)},
        "sources": {
            "policy": {"path": policy_path, "status": status, "pyyaml_available": yaml is not None},
            "skill_hint_log": {"path": sh_path, "exists": s_ex, "total_lines": s_tot, "in_window": len(entries),
                               "malformed_lines": s_bad, "bad_timestamps": s_bt, "skipped_bad_timestamp": s_sk},
            "skill_usage": {"path": usage_path, "status": usage_status},
            "projects": src_projects,
        },
        "summary": {
            "projects_scanned": len(projects),
            "projects_with_audit": sum(1 for p in src_projects if p["audit_exists"]),
            "projects_with_decisions": sum(1 for p in src_projects if p["decisions_exists"]),
            "audit_events": audit_events, "decision_blocks": len(blocks),
            "skill_hints": hints["total"], "findings_count": len(findings),
        },
        "skill_hints": hints,
        "workflow_skills": workflow,
        "policy_rules": pr,
        "blocked_patterns": blocked_out,
        "tool_activity": activity,
        "findings": findings,
        "warnings": warnings,
        "limitations": list(LIMITATIONS),
    }


def window_text(days):
    return "mọi thời điểm" if days == 0 else f"{days} ngày qua"


# ───────────────────────── in báo cáo ─────────────────────────

def render(rep):
    L = []
    w, s, src = rep["window"], rep["summary"], rep["sources"]
    if w["all_time"]:
        L.append("harness reflect · mọi thời điểm")
    else:
        L.append(f"harness reflect · cửa sổ {w['days']} ngày ({w['since'][:10]} → {w['until'][:10]})")
    L.append(f"  dự án: {s['projects_scanned']} ({s['projects_with_audit']} có audit · {s['projects_with_decisions']} có decisions)"
             f" · skill-hint: {src['skill_hint_log']['path']} · policy: {src['policy']['status']}")
    L.append("")
    L.append("── Tóm tắt phát hiện ──")
    if rep["findings"]:
        for f in rep["findings"]:
            L.append(f"  [{f['severity']}] {f['message']}")
    else:
        L.append("  (không có phát hiện đáng chú ý)")
    L.append("")
    h = rep["skill_hints"]
    L.append(f"── Trigger skill-hint ({h['total']} gợi ý · {h['unique_skills']} skill) ──")
    if not h["by_skill"]:
        L.append("  (không có dữ liệu)")
    for e in h["by_skill"]:
        ph = ", ".join(f'"{p}"' for p in e["top_phrases"])
        n = e["lifetime_uses"]
        use = "lượt dùng: không rõ" if n is None else f"đã dùng {n} lần" + (f", cuối {e['last_used'][:10]}" if e["last_used"] else "")
        L.append(f"  {e['skill']:<24} {e['count']} ({e['share_pct']}%) · {use} · cụm chính: {ph}")
    L.append("")
    wf = rep["workflow_skills"]
    if wf:
        L.append(f"── Skill trong workflow ({len(wf['skills'])} skill · {wf['transcripts']} transcript · {window_text(wf['days'])}) ──")
        for e in sorted(wf["skills"], key=lambda e: (-(e["auto_calls"] + e["typed_calls"]), e["skill"])):
            when = f" · cuối {e['last_used'][:10]}" if e["last_used"] else ""
            L.append(f"  {e['skill']:<28} {e['state']:<8} tự gọi {e['auto_calls']} · gõ tay {e['typed_calls']}{when}")
        L.append("")
    pr = rep["policy_rules"]
    L.append("── Đối chiếu rule blocking (policy.yaml ↔ decisions.jsonl) ──")
    if pr["status"] != "loaded":
        L.append(f"  policy: {pr['status']} — chỉ liệt kê rule quan sát được trong decisions.jsonl")
    for a in pr["active_blocking_rules"]:
        L.append(f"  Hoạt động:   {a['id']} {a['name']} — {a['hits']} lần ({a['projects_affected']} dự án, gần nhất {(a['last_seen'] or '?')[:10]})")
    for z in pr["zero_hit_blocking_rules"]:
        opt = " [optional]" if z["optional"] else ""
        L.append(f"  0 lần khớp:  {z['id']} {z['name']}{opt} ({z['assessment']})")
    if pr["unlisted_rules_in_logs"]:
        L.append("  Không có trong policy: " + ", ".join(pr["unlisted_rules_in_logs"]))
    if pr["non_blocking_count"] is not None:
        L.append(f"  Không chặn:  {pr['non_blocking_count']} rule quan sát/repo-only — không so chiếu với decisions.jsonl")
    L.append("")
    L.append(f"── Mẫu bị chặn lặp lại ({s['decision_blocks']} lần chặn) ──")
    if not rep["blocked_patterns"]:
        L.append("  (không có)")
    for b in rep["blocked_patterns"]:
        ex = b["examples"][0] if b["examples"] else ""
        L.append(f"  {b['rule']} · {b['pattern']}  {b['count']} lần ({b['unique_subjects']} khác nhau) · vd: {ex}")
    L.append("")
    t = rep["tool_activity"]
    L.append(f"── Hoạt động tool-call ({t['total']} lệnh) ──")
    if t["by_tool"]:
        L.append("  Phân bố: " + " · ".join(f"{e['tool']} {e['count']} ({e['share_pct']}%)" for e in t["by_tool"]))
    if t["top_files"]:
        L.append("  Tệp chạm nhiều:")
        for f in t["top_files"]:
            lab = f"{f['project']}:{f['path']}" if len(rep["sources"]["projects"]) > 1 else f["path"]
            L.append(f"    {lab}  {f['count']} (" + ", ".join(f"{k} {v}" for k, v in f["by_tool"].items()) + ")")
    if t["top_bash_heads"]:
        L.append("  Đầu lệnh Bash phổ biến: " + ", ".join(f"{e['head']} ({e['count']})" for e in t["top_bash_heads"]))
    L.append("")
    if rep["warnings"]:
        L.append("── Cảnh báo dữ liệu ──")
        L.extend(f"  - {x}" for x in rep["warnings"])
        L.append("")
    L.append("── Giới hạn phép đo ──")
    L.extend(f"  - {x}" for x in rep["limitations"])
    return "\n".join(L)


def build_parser():
    ap = argparse.ArgumentParser(prog="harness-reflect.py", description="Phản hồi bị động từ log harness (0 token, read-only).")
    ap.add_argument("--project", action="append", default=[], metavar="DIR", help="dự án cần đọc (lặp được)")
    ap.add_argument("--discover", action="append", default=[], metavar="DIR", help="quét DIR (sâu ≤4) tìm dự án (lặp được)")
    ap.add_argument("--days", type=int, default=30, help="cửa sổ N ngày (mặc định 30; 0 = mọi thời điểm)")
    ap.add_argument("--skill-hint-log", metavar="PATH", help="override ~/.claude/skill-hint.log (hoặc env SKILL_HINT_LOG)")
    ap.add_argument("--claude-state", metavar="PATH", help="file trạng thái Claude Code có khoá skillUsage (mặc định ~/.claude.json)")
    ap.add_argument("--workflow", action="append", default=[], metavar="PATH", help="tài liệu workflow cần đối chiếu với lượt gọi skill thật (lặp được)")
    ap.add_argument("--workflow-days", type=int, default=30, metavar="N", help="cửa sổ riêng cho --workflow (mặc định 30; 0 = mọi thời điểm)")
    ap.add_argument("--transcripts", metavar="DIR", default=TS.default_root(), help="transcript Claude Code (mặc định ~/.claude/projects)")
    ap.add_argument("--skills-dir", metavar="DIR", default="~/.claude/skills", help="thư mục skill đã cài")
    ap.add_argument("--settings", metavar="PATH", default="~/.claude/settings.json", help="settings có skillOverrides")
    ap.add_argument("--policy", metavar="PATH", help="policy.yaml (mặc định: cạnh bin/)")
    ap.add_argument("--top", type=int, default=10, help="số mục tối đa mỗi bảng (mặc định 10)")
    ap.add_argument("--json", action="store_true", help="xuất 1 JSON object (schema_version 1)")
    return ap


def main(argv=None):
    ap = build_parser()
    args = ap.parse_args(argv)
    if args.days < 0 or args.workflow_days < 0:
        ap.error("--days và --workflow-days phải >= 0")
    if args.top <= 0:
        ap.error("--top phải > 0")
    rep = analyse(args, datetime.datetime.now().astimezone())
    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print(render(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
