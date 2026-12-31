#!/usr/bin/env python3
"""claim-check — tìm câu "test đạt" của agent mà transcript không có lệnh test đi kèm (0 token, chỉ đọc).

Với mỗi câu báo test đạt trong transcript Claude Code, nhìn ngược lại các lệnh Bash trước nó:
  supported    cùng lượt có lệnh test và lần chạy cuối không báo lỗi
  failed_last  cùng lượt có lệnh test nhưng lần chạy cuối thoát khác 0
  earlier_run  lượt này không chạy test, chỉ có ở lượt trước trong phiên
  no_run       cả phiên tới lúc đó không có lệnh test nào
Kết quả là danh sách CẦN XEM LẠI, không phải kết luận agent nói sai.

Usage: claim-check.py [--transcripts DIR] [--project TEXT] [--days N] [--top N] [--json]
Exit: 0 chạy xong (kể cả có mục cần xem) · 2 lỗi tham số
"""
import sys

sys.dont_write_bytecode = True

import argparse
import collections
import datetime
import json
import os
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness_audit
import transcript_scan as TS

CLAIM_RE = re.compile(
    r"\b(\d+)\s*/\s*\1\s+(?:\w+\s+)?(?:tests?|pass(?:ed)?|đạt|xanh)\b"
    r"|(?<!/)(?<!/\s)\b\d+\s+(?:\w+\s+)?tests?\s+(?:đều\s+)?(?:pass(?:ed)?|đạt|xanh|qua)\b"
    r"|\b(?:all|mọi|toàn bộ|tất cả|các)\s+(?:bộ\s+)?tests?\s+(?:đều\s+)?(?:pass(?:ed)?|đạt|xanh|qua)\b", re.I)
TEST_RE = re.compile(
    r"\b(?:pytest|vitest|jest|unittest|ctest|playwright test|(?:go|cargo|swift|dotnet|node --) ?test"
    r"|(?:npm|pnpm|yarn|bun)\s+(?:-\S+\s+\S+\s+)*(?:run\s+)?(?:test|verify|check)\S*|make\s+(?:test|check|verify)"
    r"|workflow ship)\b|(?:\b(?:bash|sh|zsh|python3?|node|tsx|bun|deno|uv run)\s|\./)[^\n]*(?:\btest[-_][\w*${}-]+|\btests?/|\.test\.)", re.I)
SPLIT_RE = re.compile(r"\|\||&&|[;|\n]")
# Lệnh chỉ đọc, sửa hay ghi Git có thể nhắc tên file test mà không chạy test.
NOT_RUN_RE = re.compile(r"^\s*(?:rtk\s+(?:proxy\s+)?)?(?:git|gh|grep|rg|sed|awk|cat|head|tail|ls|wc|echo|printf|find|cp|mv|rm|mkdir|"
                        r"chmod|touch|diff|open|cd|#)\b")
FLAGGED = ("no_run", "failed_last", "earlier_run")
LIMITATIONS = [
    "Chỉ nhận ra lệnh test theo mẫu tên; lệnh test lạ bị tính là không chạy.",
    "Không thấy test do agent khác, bảng hay CI chạy: câu báo lại kết quả của họ sẽ hiện là no_run hoặc earlier_run.",
    "Lệnh ghép (pipe, ;, nhiều dòng) trả mã thoát của lệnh cuối, có thể không phải của test: đếm riêng là masked, và failed_last kèm masked là chưa chắc.",
    "Chỉ đọc transcript Claude Code; Codex và Antigravity lưu định dạng khác.",
]


def test_run(cmd):
    """→ None nếu lệnh không chạy test; ngược lại True khi mã thoát có thể là của lệnh khác (pipe, ;, xuống dòng)."""
    segments = [s for s in SPLIT_RE.split(cmd) if s.strip()]
    hits = [i for i, s in enumerate(segments) if TEST_RE.search(s) and not NOT_RUN_RE.match(s)]
    if not hits:
        return None
    return hits[-1] < len(segments) - 1 and "pipefail" not in cmd


def is_prompt(rec):
    """Bản ghi do người dùng gõ (không phải kết quả tool, nhắc của hệ thống hay thông báo tác vụ)."""
    if rec.get("type") != "user" or rec.get("isMeta"):
        return False
    texts = [str(b.get("text") or "") for b in TS.blocks(rec) if b.get("type") == "text"]
    return any(t.strip() and not t.lstrip().startswith(("<system-reminder", "<task-notification", "[Request interrupted"))
               for t in texts)


def scan(path, cutoff=None, counted=None):
    """→ [dict] các câu báo test đạt trong một transcript. counted: uuid đã đếm ở file khác (phiên nối tiếp chép lại)."""
    counted = set() if counted is None else counted
    runs, pending, turn, out, seen = [], {}, 0, [], set()
    for line, rec in TS.records(path, ('"type":"user"', '"type":"assistant"', '"type": "user"', '"type": "assistant"')):
        uid = rec.get("uuid")
        if uid and uid in seen:
            continue
        seen.add(uid)
        if is_prompt(rec):
            turn += 1
        for b in TS.blocks(rec):
            kind = b.get("type")
            if kind == "tool_use" and b.get("name") == "Bash":
                cmd = TS.tool_input(b, "command")
                masked = test_run(cmd)
                if masked is not None:
                    pending[b.get("id")] = masked
            elif kind == "tool_result" and b.get("tool_use_id") in pending:
                runs.append((turn, bool(b.get("is_error")), pending.pop(b["tool_use_id"])))
            elif kind == "text" and rec.get("type") == "assistant":
                text = str(b.get("text") or "")
                m = CLAIM_RE.search(text)
                if not m or (cutoff and str(rec.get("timestamp") or "") < cutoff) or uid in counted:
                    continue
                if uid:
                    counted.add(uid)
                here = [r for r in runs if r[0] == turn]
                status = ("failed_last" if here[-1][1] else "supported") if here else ("earlier_run" if runs else "no_run")
                quote = re.sub(r"\s+", " ", text[max(0, m.start() - 60):m.end() + 60]).strip()
                out.append({"status": status, "masked": bool(here and here[-1][2]), "ts": rec.get("timestamp"),
                            "file": path, "line": line, "quote": harness_audit.redact(quote)})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="claim-check.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("--transcripts", metavar="DIR", default=TS.default_root(), help="mặc định ~/.claude/projects")
    ap.add_argument("--project", metavar="TEXT", default="", help="chỉ lấy transcript có TEXT trong đường dẫn")
    ap.add_argument("--days", type=int, default=7, help="cửa sổ N ngày (mặc định 7; 0 = mọi thời điểm)")
    ap.add_argument("--top", type=int, default=10, help="số mục in cho mỗi loại (mặc định 10)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if args.days < 0 or args.top <= 0:
        ap.error("--days phải >= 0 và --top phải > 0")
    since = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=args.days) if args.days else None
    paths = [p for p in TS.files(args.transcripts, since.timestamp() if since else None) if args.project in p]
    counted = set()
    claims = [c for p in paths for c in scan(p, since.strftime("%Y-%m-%dT%H:%M:%S") if since else None, counted)]
    counts = collections.Counter(c["status"] for c in claims)
    rep = {"schema_version": 1, "days": args.days, "transcripts": len(paths), "claims": len(claims),
           "counts": {s: counts[s] for s in ("supported",) + FLAGGED}, "masked": sum(c["masked"] for c in claims),
           "review": [c for c in claims if c["status"] in FLAGGED], "limitations": LIMITATIONS}
    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 0
    print(f"claim-check · {rep['transcripts']} transcript · {rep['claims']} câu báo test đạt")
    print("  " + " · ".join(f"{k} {v}" for k, v in rep["counts"].items()) + f" · masked {rep['masked']}")
    for s in FLAGGED:
        rows = sorted((c for c in rep["review"] if c["status"] == s), key=lambda c: str(c["ts"]), reverse=True)
        if rows:
            print(f"── {s} ({len(rows)}) ──")
        for c in rows[:args.top]:
            print(f"  {str(c['ts'])[:16]} {os.path.basename(c['file'])[:8]}:{c['line']} {' (masked)' if c['masked'] else ''} · {c['quote']}")
    print("── Giới hạn ──")
    print("\n".join(f"  - {x}" for x in LIMITATIONS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
