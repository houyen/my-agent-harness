"""Lõi telemetry local: sự kiện JSONL append-only tại <gốc>/events/<host>/YYYY-MM.jsonl.

Mỗi máy chỉ ghi thư mục mang tên mình, nên đồng bộ events/ giữa nhiều máy không xung đột.
event_id tất định và KHÔNG chứa host/session: phiên fork/resume chép lại lịch sử, và transcript chép
sang máy khác, đều ra cùng ID nên không bị đếm lại.
Không lưu prompt, lời đáp, lệnh hay output. Chỉ dùng thư viện chuẩn.
"""

import contextlib
import hashlib
import json
import os
import re
import socket

try:
    import fcntl
except ImportError:  # Windows: không có khoá, vẫn chạy
    fcntl = None

SCHEMA_VERSION = 1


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
