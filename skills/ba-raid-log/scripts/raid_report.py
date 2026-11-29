#!/usr/bin/env python3
"""Tổng hợp nhật ký RAID (rủi ro, giả định, vấn đề, phụ thuộc) thành báo cáo ngắn. Chỉ dùng thư viện chuẩn, chỉ đọc.

  raid_report.py raid.json [--today YYYY-MM-DD] [--format json|md]

Điểm rủi ro = xác suất (1..5) × tác động (1..5). Rủi ro thiếu một trong hai số được liệt kê riêng là "chưa chấm", không bị bỏ;
vấn đề thiếu severity được liệt kê là "chưa xác định mức". Các ngưỡng dưới đây là QUY ƯỚC thông dụng, không phải chuẩn bắt buộc:
  1-4 thấp · 5-9 trung bình · 10-14 cao · 15-25 rất cao. Đội có thể đổi ngưỡng trong 'bands' của file.
Script không đánh giá xác suất hay tác động thay người: số do người chịu trách nhiệm cung cấp.
"""
import argparse
import datetime as dt
import json
import sys

DEFAULT_BANDS = [[15, "rất cao"], [10, "cao"], [5, "trung bình"], [1, "thấp"]]
OPEN_STATES = {"open", "mitigating", "in_progress"}
SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def die(msg):
    sys.exit(msg)


def parse_date(value, where):
    if value in (None, ""):
        return None
    try:
        return dt.date.fromisoformat(value)
    except (TypeError, ValueError):
        die(f"{where}: ngày phải dạng YYYY-MM-DD (đang là {value!r})")


def load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError) as e:
        die(f"không đọc được {path}: {e}")
    if not isinstance(data, dict):
        die("gốc của file phải là object")
    seen = set()
    for kind in ("risks", "assumptions", "issues", "dependencies"):
        for it in data.get(kind, []):
            iid = it.get("id")
            if not iid or iid in seen:
                die(f"{kind}: id thiếu hoặc trùng: {iid!r}")
            seen.add(iid)
    for r in data.get("risks", []):
        for f in ("probability", "impact"):
            v = r.get(f)
            if v is None:
                continue  # chưa chấm: được phép, sẽ liệt kê riêng
            if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= 5:
                die(f"{r['id']}: '{f}' phải là số nguyên 1..5 hoặc để trống (chưa chấm)")
    for i in data.get("issues", []):
        sev = i.get("severity")
        if sev is not None and sev not in SEVERITY_ORDER:
            die(f"{i['id']}: severity phải là critical|high|medium|low hoặc để trống (chưa xác định)")
    bands = data.get("bands", DEFAULT_BANDS)
    try:
        bands = sorted(([int(a), str(b)] for a, b in bands), reverse=True)
    except (TypeError, ValueError):
        die("'bands' phải là danh sách [ngưỡng, nhãn]")
    data["bands"] = bands
    return data


def band(score, bands):
    for floor, label in bands:
        if score >= floor:
            return label
    return "dưới ngưỡng"


def report(data, today):
    out = {"project": data.get("project", ""), "today": today.isoformat(), "risks": [], "unscored_risks": [], "overdue": [],
           "missing": [], "stale_assumptions": [], "open_issues_high": [], "unrated_issues": [], "summary": {}}
    for r in data.get("risks", []):
        if r.get("status", "open") not in OPEN_STATES:
            continue
        if r.get("probability") is None or r.get("impact") is None:
            gaps = [f for f in ("probability", "impact") if r.get(f) is None]
            out["unscored_risks"].append({"id": r["id"], "title": r.get("title", ""), "missing": gaps,
                                          "owner": r.get("owner", ""), "due": r.get("due", "")})
            continue
        score = r["probability"] * r["impact"]
        out["risks"].append({"id": r["id"], "title": r.get("title", ""), "score": score, "band": band(score, data["bands"]),
                             "owner": r.get("owner", ""), "status": r.get("status", "open"), "due": r.get("due", "")})
    out["risks"].sort(key=lambda x: (-x["score"], x["id"]))
    for kind in ("risks", "issues", "dependencies"):
        for it in data.get(kind, []):
            status = it.get("status", "open")
            if status not in OPEN_STATES:
                continue
            due = parse_date(it.get("due"), it["id"])
            if not it.get("owner"):
                out["missing"].append({"id": it["id"], "kind": kind, "missing": "owner"})
            if due is None:
                out["missing"].append({"id": it["id"], "kind": kind, "missing": "due"})
            elif due < today:
                out["overdue"].append({"id": it["id"], "kind": kind, "title": it.get("title", ""), "days_late": (today - due).days})
    for a in data.get("assumptions", []):
        if a.get("status", "open") == "open":
            by = parse_date(a.get("validate_by"), a["id"])
            if not a.get("owner"):
                out["missing"].append({"id": a["id"], "kind": "assumptions", "missing": "owner"})
            if by is None:
                out["missing"].append({"id": a["id"], "kind": "assumptions", "missing": "validate_by"})
            elif by < today:
                out["stale_assumptions"].append({"id": a["id"], "text": a.get("text", ""), "days_past": (today - by).days})
    for i in data.get("issues", []):
        if i.get("status", "open") not in OPEN_STATES:
            continue
        if i.get("severity") is None:
            out["unrated_issues"].append({"id": i["id"], "title": i.get("title", "")})
        elif i["severity"] in ("critical", "high"):
            out["open_issues_high"].append({"id": i["id"], "title": i.get("title", ""), "severity": i["severity"]})
    out["open_issues_high"].sort(key=lambda x: (SEVERITY_ORDER[x["severity"]], x["id"]))
    out["overdue"].sort(key=lambda x: (-x["days_late"], x["id"]))
    out["stale_assumptions"].sort(key=lambda x: (-x["days_past"], x["id"]))
    out["missing"].sort(key=lambda x: (x["id"], x["missing"]))
    out["unscored_risks"].sort(key=lambda x: x["id"])
    out["unrated_issues"].sort(key=lambda x: x["id"])
    out["summary"] = {"open_risks": len(out["risks"]) + len(out["unscored_risks"]), "unscored_risks": len(out["unscored_risks"]),
                      "unrated_issues": len(out["unrated_issues"]), "risks_very_high_or_high": sum(r["band"] in ("rất cao", "cao") for r in out["risks"]),
                      "overdue_items": len(out["overdue"]), "stale_assumptions": len(out["stale_assumptions"]),
                      "open_high_issues": len(out["open_issues_high"]), "missing_fields": len(out["missing"])}
    return out


def to_md(res):
    lines = [f"# RAID {res['project']} · {res['today']}".strip(), ""]
    s = res["summary"]
    lines.append(f"Rủi ro mở {s['open_risks']} (cao trở lên {s['risks_very_high_or_high']}, chưa chấm {s['unscored_risks']}) · "
                 f"vấn đề chưa xác định mức {s['unrated_issues']} · quá hạn {s['overdue_items']} · "
                 f"giả định quá hạn kiểm {s['stale_assumptions']} · vấn đề nghiêm trọng/cao còn mở {s['open_high_issues']} · thiếu trường {s['missing_fields']}\n")
    lines += ["## Rủi ro đang mở", "| Mã | Rủi ro | Điểm | Mức | Chủ | Hạn |", "|---|---|---|---|---|---|"]
    lines += [f"| {r['id']} | {r['title']} | {r['score']} | {r['band']} | {r['owner']} | {r['due']} |" for r in res["risks"]]
    for title, key, fmt in (("Rủi ro chưa chấm điểm (cần người chịu trách nhiệm chấm xác suất và tác động)", "unscored_risks", "{id}: {title} (thiếu {missing})"),
                            ("Vấn đề chưa xác định mức nghiêm trọng", "unrated_issues", "{id}: {title}"),
                            ("Quá hạn", "overdue", "{id} ({kind}) trễ {days_late} ngày: {title}"),
                            ("Giả định quá hạn kiểm", "stale_assumptions", "{id} quá hạn kiểm {days_past} ngày: {text}"),
                            ("Vấn đề nghiêm trọng hoặc cao còn mở", "open_issues_high", "{id} [{severity}] {title}"),
                            ("Thiếu thông tin", "missing", "{id} ({kind}) thiếu {missing}")):
        if res[key]:
            lines += ["", f"## {title}"] + ["- " + fmt.format(**x) for x in res[key]]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("raid")
    ap.add_argument("--today")
    ap.add_argument("--format", choices=["json", "md"], default="md")
    args = ap.parse_args()
    today = parse_date(args.today, "--today") or dt.date.today()
    res = report(load(args.raid), today)
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.format == "json" else to_md(res))


if __name__ == "__main__":
    main()
