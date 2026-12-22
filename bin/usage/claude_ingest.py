"""Quét transcript Claude Code (gồm subagent) thành sự kiện telemetry. Chạy lại bao nhiêu lần cũng được.

  python3 bin/usage/claude_ingest.py [--full]

- Nguồn: ~/.claude/projects/**/*.jsonl (CLAUDE_CONFIG_DIR để đổi). Chỉ đọc file đã đổi; --full đọc tất cả.
- Model local: AGENT_TELEMETRY_LOCAL_MODELS="qwen,llama" (tiền tố tên model) → chi phí 0.
- Claude Code tự dọn transcript cũ (cleanupPeriodDays), nên cần quét trước hạn đó.
Mã thoát: 0 = ổn; 1 = không ghi được.
"""

import glob
import json
import os
import re
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import telemetry  # noqa: E402

NORM = {"Bash": "shell", "BashOutput": "shell", "KillShell": "shell", "Read": "read", "NotebookRead": "read",
        "Edit": "edit", "MultiEdit": "edit", "NotebookEdit": "edit", "Write": "write", "Grep": "search",
        "Glob": "search", "LS": "search", "ToolSearch": "search", "WebFetch": "web", "WebSearch": "web",
        "Agent": "agent", "Task": "agent"}


def _int(v):
    return int(v) if isinstance(v, (int, float)) else 0


def _ms(start, end):
    try:
        a, b = (datetime.fromisoformat(t.replace("Z", "+00:00")) for t in (start, end))
        return max(0, round((b - a).total_seconds() * 1000))
    except (AttributeError, TypeError, ValueError):
        return None


def error_of(block, result):
    """(error_kind, exit_code). Chỉ rút mã phân loại từ nội dung lỗi, không giữ nội dung."""
    if not block.get("is_error"):
        return None, None
    text = block.get("content")
    if isinstance(text, list):
        text = " ".join(str(x.get("text", "")) for x in text if isinstance(x, dict))
    head = str(text or "")[:200]
    m = re.match(r"Exit code (\d+)", head)
    if m:
        return "exit_nonzero", int(m.group(1))
    if isinstance(result, dict) and result.get("interrupted"):
        return "interrupted", None
    if "doesn't want to" in head:
        return "rejected", None
    if head.startswith("<tool_use_error>"):
        return "tool_use_error", None
    if re.search(r"hook (error|blocked)", head[:80]):
        return "hook_blocked", None
    if re.search(r"permission", head[:80], re.I):
        return "permission_denied", None
    return "tool_error", None


def common(o, kind, eid, repos):
    cwd = o.get("cwd")
    if cwd not in repos:
        repos[cwd] = telemetry.repo_name(cwd)
    return telemetry.envelope("claude", kind, eid, o["timestamp"], o.get("sessionId"), o.get("agentId"),
                              bool(o.get("isSidechain")), repos[cwd])


def usage_event(o, repos):
    m, rid = o["message"], o.get("requestId")
    u = m["usage"]
    split = u.get("cache_creation") if isinstance(u.get("cache_creation"), dict) else {}
    new, read, write = (_int(u.get(k)) for k in
                        ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    w1 = min(write, _int(split.get("ephemeral_1h_input_tokens")))
    eid = (telemetry.event_id("claude", "turn_usage", rid) if rid else
           telemetry.event_id("claude", "turn_usage_msg", str(m.get("id") or o.get("uuid"))))
    model = str(m.get("model") or "")
    e = common(o, "turn_usage", eid, repos)
    e.update(request_id=rid, provider=telemetry.provider_of(model), endpoint_host=None, model=model,
             tokens_in=new + read + write, input_new=new, cache_read=read, cache_write=write,
             cache_write_5m=write - w1, cache_write_1h=w1, tokens_out=_int(u.get("output_tokens")),
             speed=u.get("speed"), inference_geo=u.get("inference_geo"),
             web_searches=_int((u.get("server_tool_use") or {}).get("web_search_requests")))
    e["cost_usd"], e["cost_source"] = telemetry.price(e)
    return e


def tool_event(o, use, started, done, repos):
    res, block = done
    name = str(use.get("name") or "")
    result = res.get("toolUseResult")
    ms = result.get("durationMs") if isinstance(result, dict) else None
    if isinstance(ms, (int, float)) and not isinstance(ms, bool):
        ms, source = round(ms), "tool_result"
    elif (ms := _ms(started, res.get("timestamp"))) is not None:
        source = "call_started_delta"
    else:
        ms = _ms(o["timestamp"], res.get("timestamp"))
        source = "unknown" if ms is None else "timestamp_delta"  # có thể gồm thời gian chờ cấp quyền
    kind, code = error_of(block, result)
    e = common(o, "tool_call", telemetry.event_id("claude", "tool_call", use["id"]), repos)
    e.update(tool_use_id=use["id"], tool_raw=name,
             tool_norm="mcp" if name.startswith("mcp__") else NORM.get(name, "other"),
             ok=not block.get("is_error"), error_kind=kind, exit_code=code, duration_ms=ms, duration_source=source)
    return e


def scan_file(path, settled):
    """(sự kiện, còn request ghi dở?, là phiên fork?, cảnh báo)"""
    requests, uses, started, results, repos, derived = {}, {}, {}, {}, {}, False
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                o = json.loads(line)
            except ValueError:
                continue  # dòng hỏng hoặc đang ghi dở
            if not isinstance(o, dict):
                continue
            t = o.get("type")
            if t == "derived-from":
                derived = True
            elif t == "call-started":
                started[o.get("toolUseId")] = o.get("timestamp")
            # api-request-blob cũng chứa bản sao tool_result, nên chỉ nhận hai type này
            if t not in ("assistant", "user") or not isinstance(o.get("timestamp"), str):
                continue
            m = o.get("message")
            if not isinstance(m, dict):
                continue
            blocks = [b for b in m["content"] if isinstance(b, dict)] if isinstance(m.get("content"), list) else []
            if t == "user":
                for b in blocks:
                    if b.get("type") == "tool_result":
                        results.setdefault(b.get("tool_use_id"), (o, b))
                continue
            for b in blocks:
                if b.get("type") == "tool_use" and isinstance(b.get("id"), str):
                    uses.setdefault(b["id"], (o, b))
            if isinstance(m.get("usage"), dict) and m.get("model") != "<synthetic>":
                key = o.get("requestId") or m.get("id") or o.get("uuid")
                rank = (m.get("stop_reason") is not None, _int(m["usage"].get("output_tokens")))
                if key and (key not in requests or rank >= requests[key][0]):
                    requests[key] = (rank, o)
    ready = [o for rank, o in requests.values() if rank[0] or settled]
    events = [usage_event(o, repos) for o in ready]
    events += [tool_event(o, b, started.get(i), results[i], repos) for i, (o, b) in uses.items() if i in results]
    return events, len(ready) < len(requests), derived, None


def paths():
    root = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(telemetry.real_home(), ".claude")
    return glob.glob(os.path.join(glob.escape(root), "projects", "**", "*.jsonl"), recursive=True)


SOURCE = telemetry.Source("claude", paths, scan_file)

if __name__ == "__main__":
    sys.exit(telemetry.main([SOURCE], __doc__, sys.argv[1:]))
