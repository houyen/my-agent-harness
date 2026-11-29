#!/usr/bin/env python3
"""Kiểm lỗi cấu trúc của sơ đồ quy trình viết bằng Mermaid flowchart (tập con đơn giản). Chỉ đọc, chỉ thư viện chuẩn.

  flow_lint.py flow.md [--format json|text]

Đọc khối ```mermaid trong file (hoặc toàn bộ file nếu không có khối). Nhận: `A([Bắt đầu])`, `B[Việc]`, `C{Điều kiện?}`,
`A --> B`, `A -->|Có| B`, `A -- Có --> B`, `subgraph Vai trò ... end`.
Báo: không có hoặc nhiều điểm bắt đầu, không có điểm kết thúc, việc không có đường ra, điều kiện thiếu nhánh hoặc nhánh
không có nhãn, nút không tới được từ điểm bắt đầu, nút nằm ngoài mọi làn vai trò. Không thay việc đọc sơ đồ bằng mắt.
"""
import argparse
import json
import re
import sys

NODE = re.compile(r"""^(?P<id>[A-Za-z_][\w]*)\s*(?:(?P<stadium>\(\[(?P<t1>.*?)\]\))|(?P<round>\(\((?P<t2>.*?)\)\))|(?P<dec>\{(?P<t3>.*?)\})|(?P<rect>\[(?P<t4>.*?)\]))?\s*$""")
EDGE = re.compile(r"-->\s*(?:\|(?P<l1>[^|]*)\|)?")
DASH_LABEL = re.compile(r"--\s+([^->]+?)\s+-->")


def mermaid_block(text):
    m = re.search(r"```mermaid\s*\n(.*?)```", text, re.S)
    return m.group(1) if m else text


def parse(src):
    nodes, edges, lanes, stack = {}, [], {}, []
    for raw in src.splitlines():
        line = raw.strip()
        if not line or line.startswith("%%") or line.lower().startswith(("flowchart", "graph", "classdef", "class ", "style ", "linkstyle")):
            continue
        if line.lower().startswith("subgraph"):
            stack.append(re.sub(r"^subgraph\s+", "", line, flags=re.I).strip().strip('"') or "lane")
            continue
        if line == "end":
            if stack:
                stack.pop()
            continue
        line = DASH_LABEL.sub(lambda m: "-->|" + m.group(1).strip() + "|", line)
        parts = re.split(r"(-->\s*(?:\|[^|]*\|)?)", line)
        toks = [p.strip() for p in parts if p.strip()]
        chain = []
        for tok in toks:
            if tok.startswith("-->"):
                lm = re.search(r"\|([^|]*)\|", tok)
                chain.append(("edge", lm.group(1).strip() if lm else ""))
            else:
                m = NODE.match(tok)
                if not m:
                    chain.append(("bad", tok))
                    continue
                nid = m.group("id")
                kind = "stadium" if m.group("stadium") else "decision" if m.group("dec") else "task"
                if m.group("stadium") or m.group("dec") or m.group("rect") or m.group("round") or nid not in nodes:
                    nodes.setdefault(nid, {"kind": kind, "text": ""})
                    if m.group("stadium") or m.group("dec") or m.group("rect") or m.group("round"):
                        nodes[nid]["kind"] = kind
                        nodes[nid]["text"] = (m.group("t1") or m.group("t3") or m.group("t4") or m.group("t2") or "").strip()
                if stack and nid not in lanes:
                    lanes[nid] = stack[-1]
                chain.append(("node", nid))
        for i in range(len(chain) - 2):
            if chain[i][0] == "node" and chain[i + 1][0] == "edge" and chain[i + 2][0] == "node":
                edges.append((chain[i][1], chain[i + 2][1], chain[i + 1][1]))
    return nodes, edges, lanes


def lint(nodes, edges, lanes):
    out = []
    add = lambda lvl, code, msg: out.append({"level": lvl, "code": code, "message": msg})
    if not nodes:
        add("error", "empty", "không đọc được nút nào")
        return out
    outs, ins = {n: [] for n in nodes}, {n: [] for n in nodes}
    for a, b, lab in edges:
        for n in (a, b):
            nodes.setdefault(n, {"kind": "task", "text": ""})
            outs.setdefault(n, [])
            ins.setdefault(n, [])
        outs[a].append((b, lab))
        ins[b].append(a)
    starts = [n for n in nodes if not ins[n]]
    ends = [n for n in nodes if not outs[n]]
    if len(starts) == 0:
        add("error", "no_start", "không có điểm bắt đầu (mọi nút đều có đường vào)")
    elif len(starts) > 1:
        add("error", "many_starts", "nhiều điểm bắt đầu: " + ", ".join(sorted(starts)))
    if not ends:
        add("error", "no_end", "không có điểm kết thúc (mọi nút đều có đường ra)")
    for n in sorted(nodes):
        k = nodes[n]["kind"]
        if k == "decision":
            if len(outs[n]) < 2:
                add("error", "decision_branches", f"điều kiện {n} chỉ có {len(outs[n])} nhánh ra")
            for b, lab in outs[n]:
                if not lab:
                    add("error", "unlabeled_branch", f"nhánh {n} → {b} của điều kiện không có nhãn")
        elif k != "stadium" and not outs[n]:
            add("error", "dead_end", f"việc {n} không có đường ra và không phải điểm kết thúc (dùng ([...]) cho điểm kết thúc)")
        elif len(outs[n]) > 1 and any(not lab for _, lab in outs[n]):
            add("warn", "implicit_branch", f"{n} rẽ nhiều nhánh nhưng không phải điều kiện hoặc thiếu nhãn")
    if len(starts) == 1:
        seen, todo = set(), [starts[0]]
        while todo:
            n = todo.pop()
            if n in seen:
                continue
            seen.add(n)
            todo += [b for b, _ in outs[n]]
        for n in sorted(set(nodes) - seen):
            add("error", "unreachable", f"nút {n} không tới được từ điểm bắt đầu")
    if lanes or any(True for _ in lanes):
        for n in sorted(nodes):
            if n not in lanes:
                add("warn", "no_lane", f"nút {n} không nằm trong làn vai trò nào")
    else:
        add("warn", "no_lanes", "sơ đồ chưa chia làn theo vai trò (subgraph)")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("flow")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args()
    try:
        text = open(args.flow, encoding="utf-8").read()
    except OSError as e:
        sys.exit(f"không đọc được {args.flow}: {e}")
    nodes, edges, lanes = parse(mermaid_block(text))
    findings = lint(nodes, edges, lanes)
    if args.format == "json":
        print(json.dumps(findings, ensure_ascii=False, indent=2))
    else:
        for f in findings:
            print(f"[{f['level']:5}] {f['code']:18} {f['message']}")
        print(f"\nTỔNG: {sum(f['level']=='error' for f in findings)} lỗi · {sum(f['level']=='warn' for f in findings)} cảnh báo · {len(nodes)} nút · {len(edges)} cạnh")
    sys.exit(1 if any(f["level"] == "error" for f in findings) else 0)


if __name__ == "__main__":
    main()
