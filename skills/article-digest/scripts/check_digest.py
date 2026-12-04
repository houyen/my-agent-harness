#!/usr/bin/env python3
"""Kiểm bản tóm tắt so với bài gốc: trích dẫn trong dấu ngoặc kép và con số có xuất hiện trong bài không. Chỉ đọc, chỉ thư viện chuẩn.

  check_digest.py article.md digest.md [--json]

Chỉ kiểm chuỗi, không kiểm ý. Dấu ... hoặc … trong trích dẫn tách nó thành nhiều đoạn, các đoạn phải xuất hiện theo thứ tự trong bài.
Mã thoát: 0 = mọi trích dẫn và số tìm thấy; 1 = có mục không tìm thấy; 2 = lỗi đầu vào.
"""
import argparse
import json
import re
import sys

QUOTE = re.compile(r'“([^”\n]+)”|"((?:\\.|[^"\\\n])+)"')
NUMBER = re.compile(r"(?<!\d)[+−-]?\d+(?:[.,:/-]\d+)*(?:\s*%)?")
GROUPED_INTEGER = re.compile(r"([+−-]?\d{1,3})([.,])\d{3}(?:\2\d{3})*")


def strip_md(text):
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = text.replace("`", "").replace("**", "").replace(r'\"', '"')
    return re.sub(r"\s+", " ", text).strip()


def quote_found(quote, article):
    parts = re.split(r"\[\.\.\.\]|\[…]|\.\.\.|…", strip_md(quote))
    parts = [part.strip() for part in parts if part.strip()]
    if not parts:
        return False
    end = 0
    for part in parts:
        position = article.find(part, end)
        if position < 0:
            return False
        end = position + len(part)
    return True


def numbers(text):
    text = re.sub(r"^\s*(?:>\s*)?\d+[.)]\s+", "", text, flags=re.MULTILINE)
    return {match.group().replace(" ", "").replace("−", "-") for match in NUMBER.finditer(strip_md(text))}


def number_key(number):
    value = number.removesuffix("%")
    if GROUPED_INTEGER.fullmatch(value):
        value = value.replace(",", "").replace(".", "")
    return value + ("%" if number.endswith("%") else "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("article")
    ap.add_argument("digest")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        art = open(a.article, encoding="utf-8").read()
        dig = open(a.digest, encoding="utf-8").read()
    except (OSError, UnicodeError) as e:
        print(f"lỗi đọc file: {e}", file=sys.stderr)
        return 2
    article = strip_md(art)
    q_all = [match.group(1) or match.group(2) for match in QUOTE.finditer(dig)]
    q_bad = [quote for quote in q_all if not quote_found(quote, article)]
    article_numbers = {number_key(number) for number in numbers(art)}
    n_all = sorted(numbers(dig))
    n_bad = [number for number in n_all if number_key(number) not in article_numbers]
    res = {"quotes": len(q_all), "quotes_not_found": q_bad, "numbers": len(n_all), "numbers_not_found": n_bad}
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"trích dẫn: {len(q_all)} · không tìm thấy: {len(q_bad)}")
        for q in q_bad:
            print(f"  ? {q[:160]}")
        print(f"số liệu: {len(n_all)} · không tìm thấy: {len(n_bad)}")
        for n in n_bad:
            print(f"  ? {n}")
    return 1 if (q_bad or n_bad) else 0


if __name__ == "__main__":
    sys.exit(main())
