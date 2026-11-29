#!/usr/bin/env python3
"""Sinh bảng kịch bản UAT từ các dòng FR/AC trong requirements.md (định dạng của /ba-requirements). Chỉ đọc, chỉ thư viện chuẩn.

  uat_from_ac.py requirements.md [--format md|csv|json]

Nhận dòng dạng:
  - FR-1 [S1] Khi ... hệ thống phải ...
    - AC-1.1 GIVEN <điều kiện> WHEN <hành động> THEN <kết quả>
Mỗi AC thành một kịch bản. Bỏ qua và báo riêng: FR không có AC, AC không đủ GIVEN/WHEN/THEN, AC còn chỗ giữ chỗ
(<...>, "chưa rõ", "chờ Q") vì chưa chạy được. Script không tự bịa bước, dữ liệu hay kết quả mong đợi.
"""
import argparse
import csv
import io
import json
import re
import sys

FR_RE = re.compile(r"^\s*[-*]\s*\*{0,2}(FR-\d+)\*{0,2}\b(.*)$")
AC_RE = re.compile(r"^\s*[-*]\s*\*{0,2}(AC-(\d+)(?:\.\d+)*)\*{0,2}\s*[:.]?\s*(.*)$")
KEYS = re.compile(r"\b(GIVEN|WHEN|THEN)\b")
PLACEHOLDER = re.compile(r"<[^>]+>|chưa rõ|chờ Q\d+|\bQ\d+\b|chưa viết được", re.IGNORECASE)


def split_gwt(text):
    parts = {}
    marks = list(KEYS.finditer(text))
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        parts[m.group(1)] = text[m.end():end].strip(" .;,")
    return parts


def parse(lines):
    frs, acs = {}, []
    for ln in lines:
        m = AC_RE.match(ln)
        if m:
            acs.append({"ac": m.group(1), "fr": f"FR-{m.group(2)}", "text": m.group(3).strip()})
            continue
        m = FR_RE.match(ln)
        if m:
            frs[m.group(1)] = re.sub(r"^\s*\[[^\]]*\]\s*", "", m.group(2)).strip()
    return frs, acs


def build(frs, acs):
    rows, skipped, covered = [], [], set()
    for a in acs:
        covered.add(a["fr"])
        gwt = split_gwt(a["text"])
        if not all(k in gwt for k in ("GIVEN", "WHEN", "THEN")):
            skipped.append({"id": a["ac"], "reason": "không đủ GIVEN/WHEN/THEN"})
            continue
        if PLACEHOLDER.search(a["text"]):
            skipped.append({"id": a["ac"], "reason": "còn chỗ giữ chỗ hoặc câu hỏi mở, chưa chạy được"})
            continue
        rows.append({"uat": f"UAT-{len(rows) + 1:03d}", "fr": a["fr"], "ac": a["ac"], "precondition": gwt["GIVEN"],
                     "steps": gwt["WHEN"], "expected": gwt["THEN"], "result": "", "tester": "", "date": "", "defect": ""})
    for fr in frs:
        if fr not in covered:
            skipped.append({"id": fr, "reason": "FR chưa có AC, không sinh được kịch bản"})
    return rows, skipped


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("requirements")
    ap.add_argument("--format", choices=["md", "csv", "json"], default="md")
    args = ap.parse_args()
    try:
        with open(args.requirements, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
    except OSError as e:
        sys.exit(f"không đọc được {args.requirements}: {e}")
    frs, acs = parse(lines)
    if not frs and not acs:
        sys.exit("không thấy dòng FR-n hay AC-n.m nào")
    rows, skipped = build(frs, acs)
    cols = ["uat", "fr", "ac", "precondition", "steps", "expected", "result", "tester", "date", "defect"]
    if args.format == "json":
        print(json.dumps({"scenarios": rows, "not_generated": skipped}, ensure_ascii=False, indent=2))
    elif args.format == "csv":
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
        print(buf.getvalue(), end="")
    else:
        print("| Mã | FR | AC | Điều kiện ban đầu | Các bước | Kết quả mong đợi | Kết quả | Người test | Ngày | Lỗi |")
        print("|---|---|---|---|---|---|---|---|---|---|")
        for r in rows:
            cells = [r[c].replace("|", "\\|") for c in cols]
            print("| " + " | ".join(cells) + " |")
        print(f"\n{len(rows)} kịch bản sinh được từ {len(acs)} AC và {len(frs)} FR.")
        if skipped:
            print("\nChưa sinh được:")
            for s in skipped:
                print(f"- {s['id']}: {s['reason']}")


if __name__ == "__main__":
    main()
