"""Lõi telemetry local: sự kiện JSONL append-only tại <gốc>/events/<host>/YYYY-MM.jsonl.

Mỗi máy chỉ ghi thư mục mang tên mình, nên đồng bộ events/ giữa nhiều máy không xung đột.
event_id tất định và KHÔNG chứa host/session: phiên fork/resume chép lại lịch sử, và transcript chép
sang máy khác, đều ra cùng ID nên không bị đếm lại.
Không lưu prompt, lời đáp, lệnh hay output. Chỉ dùng thư viện chuẩn.
"""

import collections
import contextlib
import functools
import hashlib
import json
import os
import re
import socket
import sqlite3
import sys
import time

try:
    import fcntl
except ImportError:  # Windows: không có khoá, vẫn chạy
    fcntl = None

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core  # noqa: E402

SCHEMA_VERSION = 1
STATE_VERSION = 1
SETTLE_SECONDS = 3600  # request ghi dở: chờ file đứng yên bấy lâu rồi mới ghi
MODEL_SUFFIX = re.compile(r"(\[1m\]|-\d{8}|-(low|medium|high|thinking|tiered|n))+$")  # mức effort, ngày, biến thể

# paths() → các file nguồn; scan(path, settled) → (sự kiện, còn ghi dở?, là bản fork?, cảnh báo hoặc None)
Source = collections.namedtuple("Source", "agent paths scan")


def real_home():
    h = os.environ.get("REAL_HOME") or os.path.expanduser("~")
    return h.split("/.gemini-profiles/")[0]  # agy-profile cô lập HOME theo tài khoản


def base_dir():
    return os.environ.get("AGENT_TELEMETRY_DIR") or os.path.join(real_home(), ".agent-telemetry")


def host():
    h = (os.environ.get("AGENT_TELEMETRY_HOST") or socket.gethostname()).lower().removesuffix(".local")
    return re.sub(r"[^a-z0-9._-]+", "-", h).strip(".-") or "unknown"


def event_id(*parts):
    return hashlib.sha256("|".join(("v1",) + parts).encode()).hexdigest()[:24]


def envelope(agent, kind, eid, ts, session_id, agent_id, is_sidechain, repo, profile="default"):
    return {"schema_version": SCHEMA_VERSION, "event_id": eid, "ts": ts, "kind": kind, "host": host(),
            "agent": agent, "profile": profile, "session_id": session_id, "agent_id": agent_id,
            "is_sidechain": is_sidechain, "repo": repo, "task_id": None, "attempt_id": None}


def provider_of(model):
    local = [p.strip() for p in os.environ.get("AGENT_TELEMETRY_LOCAL_MODELS", "").split(",") if p.strip()]
    if any(model.startswith(p) for p in local):
        return "local"
    return next((p for k, p in (("claude", "anthropic"), ("gemini", "google")) if k in model), "unknown")


@functools.cache
def _rates():
    return core.load_rates()


def price(e):
    """(cost_usd, cost_source) của đúng một request. report.py gọi lại khi bảng giá có thêm model."""
    if e.get("provider") == "local":
        return 0.0, "local_zero"
    rates = _rates()
    model = MODEL_SUFFIX.sub("", e.get("model") or "")
    cost = core.request_cost(rates, model, e["tokens_in"], e["cache_read"], e["cache_write"], e["tokens_out"],
                             write_1h=e.get("cache_write_1h") or 0, day=e["ts"][:10])
    if cost is None:
        return None, "unpriced"
    if e.get("speed") == "fast":
        mult = rates["models"][model].get("fast_mult")
        if not mult:
            return None, "unpriced"
        cost *= mult
    if e.get("inference_geo") == "us":
        cost *= rates.get("us_inference_mult", 1)
    cost += (e.get("web_searches") or 0) * rates.get("web_search_usd", 0)
    return round(cost, 8), "estimated"


def _origin_name(git):
    """Tên repo từ remote origin; git là thư mục .git, hoặc file .git của worktree."""
    try:
        if os.path.isfile(git):
            with open(git, encoding="utf-8") as f:
                git = os.path.join(os.path.dirname(git), f.read().split("gitdir:", 1)[1].strip())
            git = git.split("/worktrees/")[0]
        with open(os.path.join(git, "config"), encoding="utf-8") as f:
            m = re.search(r'\[remote "origin"\][^\[]*?\n\s*url\s*=\s*(\S+)', f.read())
    except (OSError, IndexError, ValueError):
        return None
    # chỉ lấy phần cuối: URL có thể chứa user/token
    return re.split(r"[/:]", m.group(1).rstrip("/"))[-1].removesuffix(".git") or None if m else None


def repo_name(cwd):
    """Tên repo, hoặc tên thư mục khi không có origin. None ở HOME và gốc đĩa (tên HOME là tên user)."""
    home = real_home()
    if not cwd or cwd.rstrip("/") in ("", home):
        return None
    d = cwd.rstrip("/")
    while d not in ("", "/", home):
        git = os.path.join(d, ".git")
        if os.path.exists(git):
            return _origin_name(git) or os.path.basename(d)
        d = os.path.dirname(d)
    return os.path.basename(cwd.rstrip("/"))


def event_files():
    root = os.path.join(base_dir(), "events")
    try:
        hosts = sorted(os.listdir(root))
    except OSError:
        return []
    out = []
    for h in hosts:
        with contextlib.suppress(OSError):
            out += [os.path.join(root, h, n) for n in sorted(os.listdir(os.path.join(root, h))) if n.endswith(".jsonl")]
    return out


def read_events():
    """Mọi sự kiện của mọi máy, đã khử trùng theo event_id. Dòng hoặc file hỏng thì bỏ qua."""
    seen = set()
    for path in event_files():
        with contextlib.suppress(OSError), open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    e = json.loads(line)
                    eid = e["event_id"]
                    if eid in seen or not e["ts"] or not e["kind"]:
                        continue
                    seen.add(eid)
                except (ValueError, TypeError, KeyError):
                    continue
                yield e


def append(events):
    """Ghi thêm vào file tháng (theo ts của sự kiện) của máy này. Lỗi I/O → OSError cho nơi gọi."""
    months = {}
    for e in sorted(events, key=lambda e: (e["ts"], e["event_id"])):
        months.setdefault(e["ts"][:7], []).append(json.dumps(e, ensure_ascii=False, separators=(",", ":")) + "\n")
    d = os.path.join(base_dir(), "events", host())
    os.makedirs(d, mode=0o700, exist_ok=True)
    for month, lines in months.items():
        with open(os.path.join(d, month + ".jsonl"), "ab+") as f:
            if f.seek(0, os.SEEK_END):
                f.seek(-1, os.SEEK_END)
                if f.read(1) != b"\n":  # lần ghi trước bị ngắt giữa dòng
                    f.write(b"\n")
            f.write("".join(lines).encode())


@contextlib.contextmanager
def lock():
    """Trả False khi tiến trình khác đang quét. Khoá nằm ngoài events/ nên không bị đồng bộ."""
    d = os.path.join(base_dir(), "state")
    os.makedirs(d, mode=0o700, exist_ok=True)
    with open(os.path.join(d, "ingest.lock"), "w") as f:
        try:
            if fcntl:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
            return
        yield True


def _mark(path):
    """Dấu nhận biết file đã đổi. SQLite ghi vào <file>-wal trước, nên tính cả file đó."""
    marks, newest = [], 0
    for p in (path, path + "-wal"):
        try:
            st = os.stat(p)
        except FileNotFoundError:
            continue
        marks += [st.st_size, st.st_mtime_ns]
        newest = max(newest, st.st_mtime)
    return marks, time.time() - newest > SETTLE_SECONDS


def _load_state(path):
    try:
        with open(path, encoding="utf-8") as f:
            s = json.load(f)
        if s["version"] == STATE_VERSION and isinstance(s["files"], dict):
            return s["files"]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return {}


def ingest(sources, full=False):
    """{'files', 'new', 'warnings'}, hoặc None khi tiến trình khác đang quét. OSError khi không ghi được."""
    with lock() as mine:
        if not mine:
            return None
        known, agents = set(), set()
        for e in read_events():
            known.add(e["event_id"])
            agents.add(e.get("agent"))
        best, states, scanned, warnings = {}, [], 0, []
        for src in sources:
            state_path = os.path.join(base_dir(), "state", src.agent + "-files.json")
            # agent chưa có sự kiện nào (vd mất events/) thì bỏ dấu cũ, dựng lại từ đầu
            state = {} if full or src.agent not in agents else _load_state(state_path)
            seen = {}
            states.append((state_path, seen))
            for path in sorted(src.paths()):
                try:
                    mark, settled = _mark(path)
                    if mark and state.get(path) == mark:
                        seen[path] = mark
                        continue
                    events, pending, copied, warning = src.scan(path, settled)
                except (OSError, sqlite3.Error, ValueError, TypeError, KeyError, IndexError) as e:
                    warnings.append(f"{os.path.basename(path)}: không đọc được ({type(e).__name__}: {e})")
                    continue
                scanned += 1
                if warning:
                    warnings.append(f"{os.path.basename(path)}: {warning}")
                elif not pending:
                    seen[path] = mark
                for e in events:
                    # cùng ID ở nhiều phiên: giữ phiên gốc, rồi tới tên phiên; không phụ thuộc thứ tự quét
                    rank = (copied, str(e["session_id"]), str(e["agent_id"] or ""))
                    if e["event_id"] not in known and (e["event_id"] not in best or rank < best[e["event_id"]][0]):
                        best[e["event_id"]] = (rank, e)
        if best:
            append([e for _, e in best.values()])
        for state_path, seen in states:  # ghi state SAU sự kiện: đứt giữa chừng thì lần sau quét lại, không mất
            with open(state_path + ".tmp", "w", encoding="utf-8") as f:
                json.dump({"version": STATE_VERSION, "files": seen}, f)
            os.replace(state_path + ".tmp", state_path)
        return {"files": scanned, "new": len(best), "warnings": warnings}


def warn(warnings, limit=5):
    for w in warnings[:limit]:
        print(f"[telemetry] CẢNH BÁO: {w}", file=sys.stderr)
    if len(warnings) > limit:
        print(f"[telemetry] CẢNH BÁO: … và {len(warnings) - limit} file khác", file=sys.stderr)


def main(sources, doc, argv):
    """CLI chung của các bộ quét."""
    if any(a != "--full" for a in argv):
        print(doc.strip())
        return 0 if argv in (["-h"], ["--help"]) else 2
    try:
        r = ingest(sources, "--full" in argv)
    except OSError as e:
        print(f"[telemetry] LỖI: không ghi được: {e}", file=sys.stderr)
        return 1
    if r is None:
        print("[telemetry] tiến trình khác đang quét, bỏ qua")
        return 0
    warn(r["warnings"])
    print(f"[telemetry] đọc {r['files']} file, thêm {r['new']} sự kiện → {base_dir()}")
    return 0
