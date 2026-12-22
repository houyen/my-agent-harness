"""Báo cáo telemetry từ events/ của mọi máy. Mặc định quét dữ liệu mới của Claude Code và agy trước khi báo cáo.

  python3 bin/usage/report.py --since 7d
  python3 bin/usage/report.py --since 2026-12-01 --repo demo --subagents only --json
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agy_ingest  # noqa: E402
import claude_ingest  # noqa: E402
import core  # noqa: E402
import telemetry  # noqa: E402

DIMS = ("host", "agent", "provider", "model", "repo")
SOURCES = (("tool_result", "tool tự báo"), ("call_started_delta", "từ lúc chạy"),
           ("timestamp_delta", "từ lúc gọi*"))
MAX_ROWS = 15


def since(text):
    """Nd = N ngày trước; YYYY-MM-DD = 0 giờ ngày đó theo giờ máy."""
    try:
        if m := re.fullmatch(r"(\d+)d", text):
            return datetime.now(timezone.utc) - timedelta(days=int(m.group(1)))
        return datetime.strptime(text, "%Y-%m-%d").astimezone()
    except (ValueError, OverflowError):
        raise argparse.ArgumentTypeError("dùng dạng 7d hoặc 2026-12-01") from None


def after(ts, start):
    try:
        t = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)) >= start
    except (AttributeError, ValueError):
        return False


def pct(values, p):
    return values[max(0, -(-len(values) * p // 100) - 1)]  # nearest-rank


def new_row():
    return {"requests": 0, "tokens_in": 0, "cache_read": 0, "tokens_out": 0, "cost": 0.0, "unpriced": 0}


def add(row, e, cost):
    row["requests"] += 1
    for k in ("tokens_in", "cache_read", "tokens_out"):
        row[k] += e.get(k) or 0
    if cost is None:
        row["unpriced"] += 1
    else:
        row["cost"] += cost


def build(events):
    total, by, sources, tools = new_row(), {d: {} for d in DIMS}, {}, {}
    for e in events:
        if e["kind"] == "turn_usage":
            cost, source = e.get("cost_usd"), e.get("cost_source")
            if cost is None:  # bảng giá có thể đã thêm model sau lúc quét
                try:
                    cost, source = telemetry.price(e)
                except (KeyError, TypeError):
                    source = "unpriced"
            add(total, e, cost)
            for d in DIMS:
                add(by[d].setdefault(str(e.get(d) or "–"), new_row()), e, cost)
            s = sources.setdefault(source, {"requests": 0, "cost": 0.0})
            s["requests"] += 1
            s["cost"] += cost or 0
        elif e["kind"] == "tool_call":
            t = tools.setdefault(str(e.get("tool_norm")), {"calls": 0, "errors": 0, "unknown": 0, "error_kinds": {}, "duration": {}})
            t["calls"] += 1
            if e.get("ok") is None:
                t["unknown"] += 1
            elif not e["ok"]:
                t["errors"] += 1
                k = str(e.get("error_kind"))
                t["error_kinds"][k] = t["error_kinds"].get(k, 0) + 1
            if e.get("duration_ms") is not None:
                t["duration"].setdefault(e.get("duration_source"), []).append(e["duration_ms"])
    for t in tools.values():
        t["duration"] = {k: {"n": len(v), "p50_ms": pct(v, 50), "p90_ms": pct(v, 90)}
                         for k, v in ((k, sorted(v)) for k, v in t["duration"].items())}
    return {"total": total, "by": by, "cost_sources": sources, "tools": tools}


def table(head, rows):
    widths = [max(len(str(r[i])) for r in [head] + rows) for i in range(len(head))]
    for r in [head] + rows:
        print("  " + "  ".join(str(c).ljust(w) if i == 0 else str(c).rjust(w)
                               for i, (c, w) in enumerate(zip(r, widths))).rstrip())


def usage_cells(name, r):
    hit = f"{r['cache_read'] / r['tokens_in']:.1%}" if r["tokens_in"] else "–"
    cost = f"${r['cost']:,.2f}" + (f" + ? ({r['unpriced']} req)" if r["unpriced"] else "")
    return [name, f"{r['requests']:,}", core.compact(r["tokens_in"]), hit, core.compact(r["tokens_out"]), cost]


def seconds(ms):
    return f"{ms / 1000:.1f}s" if ms >= 1000 else f"{ms}ms"


def show(d):
    if not d["total"]["requests"] and not d["tools"]:
        print("Chưa có dữ liệu trong khoảng đã chọn.")
        return
    print("Chi phí là ước tính theo giá API, không phải số tiền của gói thuê bao.\n")
    head = ["", "request", "token vào", "cache hit", "token ra", "chi phí"]
    table(head, [usage_cells("Tổng", d["total"])])
    for dim in DIMS:
        rows = sorted(d["by"][dim].items(), key=lambda kv: (-kv[1]["cost"], -kv[1]["requests"]))
        print()
        table([f"Theo {dim}"] + head[1:], [usage_cells(k, r) for k, r in rows[:MAX_ROWS]])
        if len(rows) > MAX_ROWS:
            print(f"  … còn {len(rows) - MAX_ROWS} dòng, xem đủ bằng --json")
    print("\n  Nguồn chi phí: " + " · ".join(f"{k} {v['requests']:,} req" for k, v in sorted(d["cost_sources"].items())))
    if not d["tools"]:
        return
    rows = []
    for k, t in sorted(d["tools"].items(), key=lambda kv: -kv[1]["calls"]):
        cells = [f"{seconds(x['p50_ms'])} / {seconds(x['p90_ms'])} ({x['n']:,})" if (x := t["duration"].get(s)) else "–"
                 for s, _ in SOURCES]
        rows.append([k, f"{t['calls']:,}", f"{t['errors']:,}",
                     f"{t['errors'] / known:.1%}" if (known := t["calls"] - t["unknown"]) else "–"] + cells)
    print()
    table(["Công cụ", "lượt", "lỗi", "% lỗi"] + [f"p50 / p90 {label}" for _, label in SOURCES], rows)
    print("  * có thể gồm thời gian chờ cấp quyền; trong ngoặc là số mẫu")
    if n := sum(t["unknown"] for t in d["tools"].values()):
        print(f"  {n:,} lượt không rõ thành công hay lỗi, không tính vào % lỗi")
    kinds = {}
    for t in d["tools"].values():
        for k, n in t["error_kinds"].items():
            kinds[k] = kinds.get(k, 0) + n
    if kinds:
        print("  Loại lỗi: " + " · ".join(f"{k} {n:,}" for k, n in sorted(kinds.items(), key=lambda kv: -kv[1])))


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--since", type=since, help="7d hoặc 2026-12-01")
    for d in ("host", "agent", "repo"):
        ap.add_argument("--" + d)
    ap.add_argument("--subagents", choices=("all", "only", "none"), default="all")
    ap.add_argument("--no-ingest", action="store_true", help="không quét dữ liệu mới")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if not a.no_ingest:
        try:
            r = telemetry.ingest([claude_ingest.SOURCE, agy_ingest.SOURCE])
            if r:
                telemetry.warn(r["warnings"])
            else:
                print("[telemetry] tiến trình khác đang quét; báo cáo dùng dữ liệu đã có", file=sys.stderr)
        except OSError as e:
            print(f"[telemetry] CẢNH BÁO: không quét được, báo cáo dùng dữ liệu đã có: {e}", file=sys.stderr)
    events = (e for e in telemetry.read_events()
              if (not a.since or after(e["ts"], a.since))
              and all(getattr(a, d) in (None, e.get(d)) for d in ("host", "agent", "repo"))
              and (a.subagents == "all" or bool(e.get("agent_id")) == (a.subagents == "only")))
    d = build(events)
    if a.json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
    else:
        show(d)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
