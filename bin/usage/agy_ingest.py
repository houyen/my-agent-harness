"""Quét lịch sử Antigravity CLI (agy, mọi profile, gồm subagent) thành sự kiện telemetry. Không cần hook.

  python3 bin/usage/agy_ingest.py [--full]

- Nguồn (chỉ đọc): ~/.gemini/antigravity-cli/conversations/*.db và ~/.gemini-profiles/*/... tương ứng.
- Đây là protobuf nội bộ của agy, không có cam kết tương thích. Số trường đo trên agy 1.6.2, xem
  docs/telemetry-agy-payloads.md. Đọc không ra thì cảnh báo, không ghi số 0.
Mã thoát: 0 = ổn; 1 = không ghi được.
"""

import collections
import contextlib
import functools
import glob
import os
import re
import sqlite3
import sys
from datetime import datetime, timezone
from urllib.parse import quote, unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import telemetry  # noqa: E402

RUNNING, DONE, INVALID, CLEARED, CANCELED, ERROR, WAITING = 2, 3, 4, 5, 6, 7, 9
ENDED = (DONE, INVALID, CLEARED, CANCELED, ERROR)
PLANNER_RESPONSE, OLD_RUN_COMMAND = 15, 21
NORM = {"run_command": "shell", "read_file": "read", "view_file": "read", "edit_file": "edit",
        "replace_file_content": "edit", "multi_replace_file_content": "edit", "write_file": "write",
        "write_to_file": "write", "grep_search": "search", "find_by_name": "search", "list_dir": "search",
        "search_web": "web", "read_url_content": "web", "invoke_subagent": "agent", "define_subagent": "agent",
        "manage_subagents": "agent"}
# RunCommand ghi "Command exited…", gemini_coder.Step ghi "The command exited…", ở vài dòng đầu
EXIT_TEXT = re.compile(r"^(?:The c|C)ommand exited with code (-?\d+)", re.M)


def _varint(b, i):
    value = shift = 0
    while True:
        value |= (b[i] & 127) << shift
        shift += 7
        i += 1
        if b[i - 1] < 128:
            return value, i


def decode(b):
    """{số trường: [giá trị]} của một message protobuf. Sai định dạng → ValueError/IndexError."""
    out, i = collections.defaultdict(list), 0
    while i < len(b):
        key, i = _varint(b, i)
        wire = key & 7
        if wire == 0:
            v, i = _varint(b, i)
        else:
            if wire == 2:
                n, i = _varint(b, i)
            elif wire in (1, 5):
                n = 8 if wire == 1 else 4
            else:
                raise ValueError(f"wire type {wire}")
            v, i = b[i:i + n], i + n
            if i > len(b):
                raise ValueError("message bị cụt")
        out[key >> 3].append(v)
    return out


def get(b, *path):
    for n in path:
        if not isinstance(b, bytes):
            return None
        b = decode(b).get(n, [None])[0]
    return b


def text(b):
    return b.decode("utf-8", "replace") if isinstance(b, bytes) else None


def seconds(b):
    """google.protobuf.Timestamp → giây."""
    if not isinstance(b, bytes):
        return None
    f = decode(b)
    return f[1][0] + (f[2][0] if f[2] else 0) / 1e9 if f[1] else None


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


@functools.cache
def parents(root):
    """{subagent: phiên cha}; DB cũ không ghi phiên cha trong gen_metadata."""
    path = os.path.join(root, "conversation_summaries.db")
    with contextlib.suppress(sqlite3.Error), contextlib.closing(connect(path)) as c:
        return dict(c.execute("SELECT conversation_id, parent_conversation_id FROM conversation_summaries "
                              "WHERE parent_conversation_id <> ''"))
    return {}


def connect(path):
    return sqlite3.connect(f"file:{quote(path)}?mode=ro", uri=True, timeout=2)


def exit_code(step_type, payload):
    """Mã thoát của run_command, None khi không rõ. Lệnh lỗi vẫn có status DONE nên phải đọc ở đây."""
    if step_type == OLD_RUN_COMMAND:
        code = get(payload, 28, 6)
    else:
        out = get(payload, 140, 2)
        done = get(out, 6)
        if (text(get(done, 1)) or "").endswith(".RunCommand"):
            code = get(done, 2, 1) or 0  # proto3 bỏ trường khi bằng 0
        else:
            m = EXIT_TEXT.search((text(get(out, 1)) or "")[:400])
            code = int(m.group(1)) if m else None
    return code - 2**64 if isinstance(code, int) and code >= 2**63 else code


def outcome(status, code, is_shell, details):
    """(ok, error_kind). Chỉ rút mã phân loại từ thông báo lỗi, không giữ nội dung."""
    if status == CANCELED:
        return False, "interrupted"
    if status in (ERROR, INVALID) or details:
        head = (text(get(details, 2)) or text(get(details, 3)) or "")[:80] if details else ""
        if re.match(r"declaring permissions|invalid arguments", head):
            return False, "tool_use_error"
        if re.search(r"permission (denied|check failed)", head, re.I):
            return False, "permission_denied"
        return False, "tool_error"
    if is_shell:
        return (None, None) if code is None else (code == 0, "exit_nonzero" if code else None)
    return True, None


def duration(m):
    """Lần RUNNING cuối tới lúc kết thúc: không gồm thời gian chờ cấp quyền (WAITING)."""
    start = end = None
    for entry in decode(m[26][0])[1] if m[26] else ():
        f = decode(entry)
        status, at = f[1][0] if f[1] else 0, seconds(f[2][0]) if f[2] else None
        if status == RUNNING:
            start = at
        elif status in (DONE, CANCELED, ERROR):
            end = at
    source = "call_started_delta"
    if start is None or end is None:
        start, end = (seconds(m[k][0]) if m[k] else None for k in (32, 8))
        source = "timestamp_delta"
    if start is None or end is None or end < start:
        return None, "unknown"
    return round((end - start) * 1000), source


def scan(path, settled):
    cid = os.path.basename(path)[:-3]
    root = os.path.dirname(os.path.dirname(path))
    profile = m.group(1) if (m := re.search(r"/\.gemini-profiles/([^/]+)/", path)) else "default"
    events, pending, answers, decoded = [], False, 0, 0
    with contextlib.closing(connect(path)) as c:
        c.execute("BEGIN")  # một ảnh chụp nhất quán dù agy đang ghi
        copied = c.execute("SELECT count(*) FROM parent_references").fetchone()[0] > 0
        models, parent = {}, None
        for (data,) in c.execute("SELECT data FROM gen_metadata"):
            g = decode(get(data, 1) or b"")
            if g[4] and (rid := text(get(g[4][0], 11))) and g[19]:
                models[rid] = text(g[19][0])
            info = {text(get(kv, 1)): text(get(kv, 2)) for kv in g[20]}
            if info.get("parent_cascade_id"):
                parent = info.get("root_cascade_id") or info["parent_cascade_id"]
        parent = parent or parents(root).get(cid)
        blob = c.execute("SELECT data FROM trajectory_metadata_blob").fetchone()
        uri = text(get(blob[0], 7)) if blob else None
        repo = telemetry.repo_name(unquote(uri.removeprefix("file://"))) if uri else None

        def envelope(kind, eid, at):
            return telemetry.envelope("agy", kind, eid, iso(at), parent or cid, cid if parent else None,
                                      bool(parent), repo, profile)

        steps = c.execute("SELECT idx, step_type, status, metadata, error_details FROM steps").fetchall()
        for idx, step_type, status, metadata, details in steps:
            m = decode(metadata or b"")
            answers += step_type == PLANNER_RESPONSE and status == DONE
            if not (m[9] or m[4]):
                continue
            if status not in ENDED and not (settled and m[9]):
                pending = pending or not settled
                continue
            at = seconds(m[1][0]) if m[1] else None
            if at is None:
                raise ValueError("bước không có thời điểm")
            origin = "%s:%s" % (text(get(m[20][0], 1)), get(m[20][0], 2) or 0) if m[20] else f"{cid}:{idx}"
            if m[9]:
                u = decode(m[9][0])
                new, cached, out = (u[k][0] if u[k] else 0 for k in (2, 5, 3))
                rid = text(u[11][0]) if u[11] else None
                eid = (telemetry.event_id("agy", "turn_usage", rid) if rid else
                       telemetry.event_id("agy", "turn_usage_step", origin))
                model = models.get(rid) or ""
                e = envelope("turn_usage", eid, at)
                # agy không tách token ghi cache: phần đó nằm trong input_new
                e.update(request_id=rid, provider=telemetry.provider_of(model), endpoint_host=None, model=model,
                         tokens_in=new + cached, input_new=new, cache_read=cached, cache_write=0,
                         cache_write_5m=0, cache_write_1h=0, tokens_out=out)
                e["cost_usd"], e["cost_source"] = telemetry.price(e)
                events.append(e)
                decoded += 1
            if m[4]:
                name = text(get(m[4][0], 2)) or ""
                shell = name == "run_command"
                code = None
                if shell:
                    code = exit_code(step_type, c.execute("SELECT step_payload FROM steps WHERE idx = ?",
                                                          (idx,)).fetchone()[0])
                ok, kind = outcome(status, code, shell, details)
                # toolCall.id do model sinh có thể trùng, nên khoá theo UUID của bước
                eid = (telemetry.event_id("agy", "tool_call", text(m[35][0])) if m[35] else
                       telemetry.event_id("agy", "tool_call_step", origin))
                ms, source = duration(m)
                e = envelope("tool_call", eid, at)
                e.update(tool_use_id=text(get(m[4][0], 1)), tool_raw=name,
                         tool_norm="mcp" if name.startswith("mcp") else NORM.get(name, "other"), ok=ok,
                         error_kind=kind, exit_code=code, duration_ms=ms, duration_source=source)
                events.append(e)
    warning = "có lời đáp nhưng không giải mã được token; agy có thể đã đổi cấu trúc" if answers and not decoded else None
    return events, pending, copied, warning


def paths():
    home = glob.escape(telemetry.real_home())
    tail = os.path.join(".gemini", "antigravity-cli", "conversations", "*.db")
    return glob.glob(os.path.join(home, tail)) + glob.glob(os.path.join(home, ".gemini-profiles", "*", tail))


SOURCE = telemetry.Source("agy", paths, scan)

if __name__ == "__main__":
    sys.exit(telemetry.main([SOURCE], __doc__, sys.argv[1:]))
