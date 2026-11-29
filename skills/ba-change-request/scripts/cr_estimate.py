#!/usr/bin/env python3
"""Gộp ước lượng công sức của một change request thành chi phí và tác động lịch. Chỉ dùng thư viện chuẩn.

  cr_estimate.py estimate.json [--format json|md]

estimate.json:
  {"currency": "USD", "contingency_pct": 15, "approval_threshold": 5000,
   "rates": {"dev": 400, "qa": 300},            # đơn giá mỗi người-ngày, theo vai trò
   "team": {"dev": 2, "qa": 1},                 # tuỳ chọn: số người song song, để ước thời gian lịch
   "items": [{"id": "FR-3", "role": "dev", "min": 2, "likely": 3, "max": 6, "note": "..."}]}

Kỳ vọng mỗi mục theo PERT: (min + 4*likely + max) / 6. Con số đầu vào do người ước lượng (dev lead, QA lead) cung cấp;
script không tự đặt số nào. Kết quả là công cụ hỗ trợ quyết định, không thay đàm phán.
"""
import argparse
import json
import sys


def die(msg):
    sys.exit(msg)


def load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError) as e:
        die(f"không đọc được {path}: {e}")
    rates = data.get("rates")
    items = data.get("items")
    if not isinstance(rates, dict) or not rates:
        die("thiếu 'rates' (đơn giá theo vai trò)")
    for role, rate in rates.items():
        if isinstance(rate, bool) or not isinstance(rate, (int, float)) or rate < 0:
            die(f"đơn giá vai trò {role} phải là số không âm")
    if not isinstance(items, list) or not items:
        die("thiếu danh sách 'items'")
    seen = set()
    for it in items:
        iid = it.get("id")
        if not iid or iid in seen:
            die(f"id thiếu hoặc trùng: {iid!r}")
        seen.add(iid)
        if it.get("role") not in rates:
            die(f"{iid}: vai trò {it.get('role')!r} không có trong 'rates'")
        for f in ("min", "likely", "max"):
            v = it.get(f)
            if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0:
                die(f"{iid}: '{f}' phải là số không âm")
        if not it["min"] <= it["likely"] <= it["max"]:
            die(f"{iid}: cần min <= likely <= max")
    pct = data.get("contingency_pct", 0)
    if isinstance(pct, bool) or not isinstance(pct, (int, float)) or pct < 0:
        die("contingency_pct phải là số không âm")
    team = data.get("team", {})
    for role, n in team.items():
        if role not in rates or isinstance(n, bool) or not isinstance(n, (int, float)) or n <= 0:
            die(f"team[{role}] không hợp lệ")
    return data


def compute(data):
    rates, team = data["rates"], data.get("team", {})
    pct = data.get("contingency_pct", 0)
    roles, rows, warns = {}, [], []
    for it in data["items"]:
        exp = (it["min"] + 4 * it["likely"] + it["max"]) / 6
        r = roles.setdefault(it["role"], {"min": 0.0, "expected": 0.0, "max": 0.0})
        r["min"] += it["min"]
        r["expected"] += exp
        r["max"] += it["max"]
        rows.append({"id": it["id"], "role": it["role"], "expected_days": round(exp, 2), "note": it.get("note", "")})
        if it["min"] == 0 and it["max"] > 0:
            warns.append(f"{it['id']}: min bằng 0 nhưng max > 0, ước lượng chưa chắc chắn")
        elif it["min"] > 0 and it["max"] / it["min"] > 3:
            warns.append(f"{it['id']}: khoảng ước lượng rộng (max gấp hơn 3 lần min)")
    out_roles = {}
    total = {"min": 0.0, "expected": 0.0, "max": 0.0}
    schedule = 0.0
    for role, r in sorted(roles.items()):
        rate = rates[role]
        out_roles[role] = {k: round(r[k], 2) for k in r}
        out_roles[role]["cost_expected"] = round(r["expected"] * rate, 2)
        for k in total:
            total[k] += r[k] * rate
        n = team.get(role)
        if n:
            schedule = max(schedule, r["expected"] / n)
    mult = 1 + pct / 100
    cost = {"optimistic": round(total["min"], 2), "expected": round(total["expected"], 2), "pessimistic": round(total["max"], 2),
            "expected_with_contingency": round(total["expected"] * mult, 2)}
    result = {"currency": data.get("currency", ""), "contingency_pct": pct, "items": rows, "by_role": out_roles, "cost": cost,
              "calendar_days_if_parallel": round(schedule, 1) if team else None, "warnings": warns}
    thr = data.get("approval_threshold")
    if thr is not None:
        result["needs_higher_approval"] = cost["expected_with_contingency"] > thr
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("estimate")
    ap.add_argument("--format", choices=["json", "md"], default="json")
    args = ap.parse_args()
    res = compute(load(args.estimate))
    if args.format == "json":
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return
    cur = res["currency"]
    print("| Vai trò | Ngày min | Ngày kỳ vọng | Ngày max | Chi phí kỳ vọng |")
    print("|---|---|---|---|---|")
    for role, r in res["by_role"].items():
        print(f"| {role} | {r['min']} | {r['expected']} | {r['max']} | {r['cost_expected']} {cur} |")
    c = res["cost"]
    print(f"\nChi phí: lạc quan {c['optimistic']}, kỳ vọng {c['expected']}, bi quan {c['pessimistic']} {cur}; "
          f"kỳ vọng cộng dự phòng {res['contingency_pct']}% = {c['expected_with_contingency']} {cur}.")
    if res["calendar_days_if_parallel"] is not None:
        print(f"Thời gian lịch ước tính nếu làm song song theo 'team': {res['calendar_days_if_parallel']} ngày.")
    if "needs_higher_approval" in res:
        print("Vượt ngưỡng duyệt: " + ("CÓ, cần cấp duyệt cao hơn." if res["needs_higher_approval"] else "không."))
    for w in res["warnings"]:
        print(f"Lưu ý: {w}")


if __name__ == "__main__":
    main()
