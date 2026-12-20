#!/usr/bin/env python3
"""Hook sự kiện cho harness PoC (ngoài PreToolUse/llmwiki-validate):
  stop     R3 index-sync   — chặn kết thúc lượt nếu wiki/index.md lệch file thật (exit 2)
  audit    R4 log-append   — ghi .claude/audit/audit.jsonl (Write/Edit: path · Bash: lệnh ĐÃ CHE secret) + log.md
  session  R8 health       — in trạng thái + CHECK DRIFT vs remote (cảnh báo nếu policy lệch)
  docs     R10 docs-gate   — mỗi N prompt: inject directive đề nghị bổ sung docs + gọi /docs-site-macos
  knowledgelib R19         — mỗi N prompt: nhắc tra KnowledgeLib (MCP global) trước khi tự bịa
  browser-guard R22        — PreToolUse Bash: chặn mở trình duyệt hệ thống, bắt dùng Orca browser (exit 2)

MỌI lỗi → fail-open (exit 0). Drift-check opt-in (env HARNESS_REMOTE_POLICY), best-effort, tắt bằng LLMWIKI_NO_DRIFT=1.
"""
import glob
import json
import os
import sys

try:  # tiện ích chung (redact + decisions.jsonl); thiếu file → hook vẫn chạy, chỉ mất bản ghi
    import harness_audit as HA
except Exception:
    HA = None

# Drift-check opt-in: đặt HARNESS_REMOTE_POLICY=<raw url policy.yaml> để so với bản gốc.
REMOTE_POLICY = os.environ.get("HARNESS_REMOTE_POLICY", "")


def root():
    return os.environ.get("CLAUDE_PROJECT_DIR", ".")


def _stdin():
    try:
        return json.load(sys.stdin)
    except Exception:
        return {}


def _audit_dir():
    d = os.path.join(root(), ".claude/audit")
    os.makedirs(d, exist_ok=True)
    return d


# R4 — sinh log.md (người đọc được) từ audit.jsonl
def _machine_log():
    d = os.path.join(root(), ".claude/audit")
    jf = os.path.join(d, "audit.jsonl")
    if not os.path.exists(jf):
        return
    try:
        recs = [json.loads(x) for x in open(jf, encoding="utf-8") if x.strip()]
    except Exception:
        return
    out = ["# Machine log (R4 — sinh tự động từ audit.jsonl + decisions.jsonl, đừng sửa tay)", ""]
    for e in recs[-300:]:
        what = e.get("path") or (e.get("cmd") or "")[:120].replace("\n", " ")
        out.append(f"- {e.get('ts', '')} · {e.get('tool', '')} · {what}".rstrip(" ·"))
    dec = HA.read_jsonl(os.path.join(d, "decisions.jsonl")) if HA else []
    if dec:
        out += ["", f"## Bị chặn ({len(dec)} lần, chi tiết ở decisions.jsonl)", ""]
        for e in dec[-50:]:
            what = (e.get("subject") or "")[:120].replace("\n", " ")
            out.append(f"- {e.get('ts', '')} · {e.get('rule', '')} · {e.get('tool', '')} · {what}")
    try:
        open(os.path.join(d, "log.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    except OSError:
        pass


def _gitignored(path, cwd):
    """True nếu path bị .gitignore loại (archive/draft/html local-only — khớp canonical
    index_sync.py: file gitignored KHÔNG bắt buộc có trong index). Fail-open: git lỗi → False."""
    try:
        import subprocess
        return subprocess.run(["git", "check-ignore", "-q", path],
                              cwd=cwd, capture_output=True, timeout=5).returncode == 0
    except Exception:
        return False


def m_stop():
    r = root()
    _machine_log()  # R4: làm tươi log.md cuối lượt
    idx = os.path.join(r, "llmwiki/wiki/index.md")
    if not os.path.exists(idx):
        return 0
    try:
        index = open(idx, encoding="utf-8").read()
    except OSError:
        return 0
    missing = []
    for sub in ("concepts", "entities", "sources", "draft", "architecture", "tours"):  # khớp global index_sync
        for f in glob.glob(os.path.join(r, "llmwiki/wiki", sub, "**", "*.md"), recursive=True):
            base = os.path.basename(f)
            if base in ("README.md", "_template.md", "index.md", "log.md"):
                continue
            if base[:-3] not in index and not _gitignored(f, r):  # bỏ qua file gitignored (archive/draft local-only)
                missing.append(os.path.relpath(f, r))
    if missing:
        sys.stderr.write("[R3 index-sync] wiki/index.md chưa liệt kê: " + ", ".join(missing[:10]) +
                         ("…" if len(missing) > 10 else "") + " — cập nhật index trước khi kết thúc.\n")
        return 2
    return 0


def m_audit():
    data = _stdin()
    try:
        import datetime
        tool, ti = data.get("tool_name"), (data.get("tool_input") or {})
        rec = {"ts": datetime.datetime.now().isoformat(timespec="seconds"),
               "tool": tool,
               "path": ti.get("file_path")}
        if tool == "Bash":
            # lệnh đã CHẠY (PostToolUse) → dữ liệu cho harness-replay đo luật mới. Che secret trước khi ghi.
            if os.environ.get("HARNESS_AUDIT_NO_BASH") == "1" or HA is None:
                return 0
            rec.pop("path")
            rec["cmd"] = HA.redact(ti.get("command") or "")
        with open(os.path.join(_audit_dir(), "audit.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        _machine_log()  # R4 full: log.md sinh từ jsonl
    except Exception:
        pass
    return 0


def m_session():
    pol = os.path.join(root(), "harness/poc-vendor-neutral/policy.yaml")
    if not os.path.isfile(pol):  # chạy ngay trong repo harness: policy.yaml nằm cạnh bin/
        pol = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "policy.yaml")
    n = 0
    try:
        import yaml
        n = len((yaml.safe_load(open(pol, encoding="utf-8")) or {}).get("rules", {}))
    except Exception:
        pass
    print(f"[harness] {n} rule đang gác (policy.yaml) — vi phạm bị hook chặn ngay. Kiểm hook: /hooks")
    # R8 full: check drift vs remote (best-effort, fail-open, tắt bằng LLMWIKI_NO_DRIFT=1)
    if REMOTE_POLICY and os.environ.get("LLMWIKI_NO_DRIFT") != "1":
        try:
            import hashlib
            import urllib.request
            local = hashlib.md5(open(pol, "rb").read()).hexdigest()
            remote = hashlib.md5(urllib.request.urlopen(REMOTE_POLICY, timeout=2).read()).hexdigest()
            if local != remote:
                print("[harness R8] policy.yaml LỆCH remote (HARNESS_REMOTE_POLICY) — "
                      "cập nhật lại từ nguồn nếu muốn đồng bộ")
        except Exception:
            pass
    return 0


def m_docs():
    every = int(os.environ.get("LLMWIKI_DOCS_GATE_EVERY", "5") or 5)
    try:
        p = os.path.join(_audit_dir(), ".docs-gate.json")
        try:
            c = json.load(open(p)).get("n", 0)
        except Exception:
            c = 0
        c += 1
        json.dump({"n": c}, open(p, "w"))
        if every > 0 and c % every == 0:
            # R10 full: inject DIRECTIVE (UserPromptSubmit stdout → vào context → Claude hành động).
            # 2 trụ: TÀI LIỆU (docs-site-macos) + ĐÁNH GIÁ/eval (wikieval) — hỏi user TRƯỚC khi chạy nặng.
            print(f"[harness R10 docs-gate] Đã qua {every} lượt. ĐỀ NGHỊ với user 2 việc — hỏi trước khi chạy: "
                  f"(1) BỔ SUNG TÀI LIỆU cho {every} việc gần đây? Đồng ý → /docs-site-macos "
                  f"(hoặc /cursor-animated-sites cho luồng/sequence), rồi viết output-report (YAML frontmatter, OKF). "
                  f"(2) BỔ SUNG ĐÁNH GIÁ/eval? Đồng ý → skill `wikieval` thêm/chạy case cho phần vừa làm "
                  f"(output agent thì `trace-grader`/`council`). Từ chối → bỏ qua, không nhắc lại lượt này.")
    except Exception:
        pass
    return 0


def _knowledgelib_available():
    """KnowledgeLib tuỳ chọn: có khi MCP đã đăng ký (~/.claude.json) hoặc KNOWLEDGELIB_HOME trỏ tới kho thật.
    HARNESS_KNOWLEDGELIB=off ép tắt, =on ép bật (dùng cho test/CI)."""
    flag = (os.environ.get("HARNESS_KNOWLEDGELIB") or "").lower()
    if flag in ("off", "0", "false"):
        return False
    if flag in ("on", "1", "true"):
        return True
    home = os.environ.get("KNOWLEDGELIB_HOME")
    if home and os.path.isfile(os.path.join(os.path.expanduser(home), "src", "mcp_server.py")):
        return True
    try:
        cfg = json.load(open(os.path.expanduser("~/.claude.json")))
        return "knowledgelib" in (cfg.get("mcpServers") or {})
    except Exception:
        return False


def _load_memory_preload():
    """Import bin/memory-preload.py cùng thư mục mà không tạo subprocess hay .pyc. Fail-open → None."""
    try:
        import importlib.util
        mod_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "memory-preload.py")
        if not os.path.isfile(mod_path):
            return None
        spec = importlib.util.spec_from_file_location("memory_preload", mod_path)
        if spec is None or spec.loader is None:
            return None
        mod = importlib.util.module_from_spec(spec)
        prev_no_pyc = sys.dont_write_bytecode
        sys.dont_write_bytecode = True
        try:
            spec.loader.exec_module(mod)
        finally:
            sys.dont_write_bytecode = prev_no_pyc
        return mod
    except Exception:
        return None


def m_knowledgelib():
    """R19 memory-preload + knowledgelib-nudge:
    1) Nếu prompt khớp tri thức cục bộ trong self-docs/ → bơm verbatim block (0 MCP round-trip) và dừng.
    2) Ngược lại (không khớp / stdin rỗng / không có self-docs / HARNESS_MEMORY_PRELOAD=off) → rơi về
       nhắc tra KnowledgeLib MCP mỗi N prompt như cũ. Không chặn."""
    data = _stdin()
    if not isinstance(data, dict):
        data = {}
    prompt = (data.get("prompt") or "").strip() if isinstance(data.get("prompt"), str) else ""
    sid = str(data.get("session_id") or "none")
    if prompt and (os.environ.get("HARNESS_MEMORY_PRELOAD") or "").strip().lower() not in ("off", "0", "false"):
        try:
            mp = _load_memory_preload()
            if mp is not None:
                block = mp.hook_preload(root(), prompt, sid)
                if block:
                    print(block)
                    return 0
        except Exception:
            pass

    every = int(os.environ.get("LLMWIKI_KNOWLEDGELIB_GATE_EVERY", "5") or 5)
    if not _knowledgelib_available():
        return 0  # KnowledgeLib là tuỳ chọn: chưa cài thì im lặng, không nhắc gọi tool không tồn tại
    try:
        p = os.path.join(_audit_dir(), ".knowledgelib-gate.json")
        try:
            c = json.load(open(p)).get("n", 0)
        except Exception:
            c = 0
        c += 1
        json.dump({"n": c}, open(p, "w"))
        if every > 0 and c % every == 0:
            print(f"[harness R19 knowledgelib-nudge] Đã qua {every} lượt prompt. Khi câu hỏi cần domain-knowledge: "
                  f"gọi MCP `knowledgelib_search` lấy dữ liệu tham khảo. "
                  f"NGUYÊN TẮC: KnowledgeLib là dữ liệu/kinh nghiệm tác giả đã làm qua, dùng làm nền/tham khảo chứ "
                  f"KHÔNG cứng nhắc base hoàn toàn vào đó (có thể là kiến thức basic hoặc đã cũ); "
                  f"AI PHẢI chủ động kết hợp và bổ sung thêm kiến thức chuyên sâu/cập nhật của AI.")
    except Exception:
        pass
    return 0


_BROWSERS = ("chrome", "safari", "firefox", "brave", "edge", "opera", "vivaldi", "chromium")
_OPENERS = {"xdg-open", "gnome-open", "sensible-browser", "x-www-browser"}
_WRAPPERS = {"sudo", "env", "command", "nohup", "exec", "time"}
_SHELLS = {"bash", "sh", "zsh", "dash"}


def _is_system_browser_cmd(cmd):
    """Trả về ĐOẠN shell mở trình duyệt hệ thống (truthy), hoặc False. Chỉ soi token đầu đoạn (sau khi
    bỏ wrapper/env-assign), KHÔNG soi chuỗi nằm trong tham số → không chặn nhầm commit message."""
    import re
    import shlex
    def segments():
        if isinstance(cmd, list):
            yield shlex.join(cmd), cmd
            return
        for seg in re.split(r"\s*(?:&&|\|\||;|\||\n)\s*", cmd):
            try:
                yield seg, shlex.split(seg)
            except ValueError:
                yield seg, seg.split()

    for seg, t in segments():
        while t and (t[0] in _WRAPPERS or ("=" in t[0] and not t[0].startswith("-"))):
            t = t[1:]
        if not t:
            continue
        head, args = os.path.basename(t[0]), t[1:]
        # bash -c / bash -lc "<script>" (Codex hay gửi argv dạng này): soi tiếp script bên trong.
        if head in _SHELLS:
            for i, a in enumerate(args[:-1]):
                if re.fullmatch(r"-[a-zA-Z]*c[a-zA-Z]*", a):
                    inner = _is_system_browser_cmd(args[i + 1])
                    if inner:
                        return inner
                    break
        if head in _OPENERS:
            return seg.strip() or True
        if head == "open":
            for i, a in enumerate(args):
                al = a.lower()
                if al.startswith(("http://", "https://")) or al.endswith((".html", ".htm")):
                    return seg.strip() or True
                if a in ("-a", "-b") and i + 1 < len(args):
                    v = args[i + 1].lower()
                    if v == "arc" or any(b in v for b in _BROWSERS):
                        return seg.strip() or True
        if head.startswith("python") and ("webbrowser" in args or any("webbrowser.open" in a for a in args)):
            return seg.strip() or True
        if head == "osascript" and any("open location" in a for a in args):
            return seg.strip() or True
    return False


# Hook CHẶN nào replay được: event_action → hàm thuần (lệnh Bash → đoạn khớp | False).
# Thêm một hook chặn mới mà muốn harness-replay đo được thì khai báo ở đây.
REPLAYABLE = {"browser-guard": lambda cmd: _is_system_browser_cmd(cmd)}


# Chỉ dẫn R22 dùng chung cho hook Claude (m_browser_guard) và adapter Codex (codex-hook.py).
R22_GUIDANCE = ("Dùng bộ 3 browser chuẩn: (1) Đọc/cào Markdown nhanh: `moli fetch <url> --dump markdown --wait domstable`; "
                "(2) Tự hành nhiều bước: `browser-use` qua Moli CDP (`moli serve --cdp-port 9222 --layout`); "
                "(3) Trực quan/UI QA/2FA: `orca tab create --url <url> --json` (rồi `orca snapshot`/`orca screenshot`). "
                "Site chặn browser nhúng → in URL cho user tự dán, đừng tự mở Chrome.")


def m_browser_guard():
    """R22 orca-browser-only: PreToolUse(Bash) — chặn (exit 2) lệnh mở trình duyệt mặc định của
    hệ thống; nhắc dùng `orca tab create --url`. Mở khoá tạm: HARNESS_ALLOW_SYSTEM_BROWSER=1."""
    if os.environ.get("HARNESS_ALLOW_SYSTEM_BROWSER") == "1":
        return 0
    try:
        d = _stdin()
        if d.get("tool_name") != "Bash":
            return 0
        cmd = (d.get("tool_input") or {}).get("command") or ""
        hit = _is_system_browser_cmd(cmd)
        if hit:
            if HA:
                HA.record_decision("R22", "orca-browser-only", "Bash", d.get("tool_input"),
                                   hit if isinstance(hit, str) else None, __file__)
            sys.stderr.write("[harness R22 orca-browser-only] Không mở trình duyệt mặc định của hệ thống. "
                             + R22_GUIDANCE + "\n")
            return 2
    except Exception:
        pass
    return 0


def m_session_end():
    """R17 problem-tree-flush: phiên chạm framework mà sổ chưa cập nhật → append stub pending
    bằng code thuần (0 token). Fail-open mọi nhánh. Bản vendor-neutral của
    llmwiki/.claude/hooks/session_end.py::flush_problem_tree."""
    import datetime
    import re
    import subprocess
    r = root()
    tree = None
    for rel in ("llmwiki/html/fdk-problem-tree.html", "llmwiki/html/problem-tree.html"):
        if os.path.isfile(os.path.join(r, rel)):
            tree = os.path.join(r, rel)
            break
    if not tree:
        return 0
    try:
        diff = subprocess.run(["git", "diff", "--name-only", "HEAD"], cwd=r,
                              capture_output=True, text=True, timeout=10).stdout.split()
        st = subprocess.run(["git", "status", "--porcelain"], cwd=r,
                            capture_output=True, text=True, timeout=10).stdout
        touched = set(diff) | {l[3:] for l in st.splitlines() if l.startswith("?? ")}
    except Exception:
        return 0
    names = ("fdk-problem-tree.html", "problem-tree.html")
    fw = sorted(p for p in touched
                if p.startswith(("skills/", "harness/", "llmwiki/", "fdk/")) and not p.endswith(names))
    if not fw or any(p.endswith(names) for p in touched):
        return 0
    try:
        html = open(tree, encoding="utf-8").read()
        m = re.search(r'(id="tree-data">\s*)(\[.*?\])(\s*</script>)', html, re.S)
        if not m:
            return 0
        nodes = json.loads(m.group(2))
        n = sum(1 for x in nodes if str(x.get("id", "")).startswith("p-auto-")) + 1
        nodes.append({
            "id": f"p-auto-{n:02d}", "parent": None,
            "title": "Thẻ ghi-tạm tự động: phiên chạm framework, chưa vào sổ",
            "desc": "Bề mặt bị chạm: " + ", ".join(fw[:8]) + (" …" if len(fw) > 8 else "")
                    + ". Thẻ do hook SessionEnd tự ghi (flush — xả sổ trước khi thoát).",
            "status": "open", "scope": [],
            "date": datetime.date.today().strftime("%d/%m/%y"),
            "session": (_stdin().get("session_id") or "unknown")[:8], "pending": True,
        })
        out = html[:m.start(2)] + json.dumps(nodes, ensure_ascii=False, indent=2) + html[m.end(2):]
        open(tree, "w", encoding="utf-8").write(out)
    except Exception:
        pass
def m_knowledgelib_sync():
    """R21 self-docs-sync: tự động trích xuất & đồng bộ self-docs/ sang KnowledgeLib tập trung."""
    import subprocess
    r = root()
    self_docs_dir = os.path.join(r, "self-docs")
    if not os.path.isdir(self_docs_dir):
        return 0

    kl_home = os.environ.get("KNOWLEDGELIB_HOME") or os.path.expanduser("~/.local/share/knowledgelib_data")
    extractor_script = os.path.join(kl_home, "src", "extract_tech_notes.py")
    if not os.path.isfile(extractor_script):
        return 0

    # Đang chạy ngay trong repo KnowledgeLib: src == dest. Import self->self phân loại lại file ở gốc
    # self-docs/ vào thư mục con (sinh bản trùng, vd integration/memory-index.md), ghi đè unit và bump
    # last_verified mỗi lượt, rồi còn kéo catalog từ mạng. Không có gì để đồng bộ -> bỏ qua.
    if os.path.realpath(r) == os.path.realpath(kl_home):
        return 0

    target_dest = os.path.join(kl_home, "self-docs")
    try:
        res = subprocess.run(
            [sys.executable, extractor_script, "--src", self_docs_dir, "--dest", target_dest],
            capture_output=True, text=True, timeout=25
        )
        if res.returncode == 0:
            # Không có unit nào mới/đổi (extractor dedup theo nội dung) -> bỏ qua memory_loader + sync nặng
            # (tải catalog từ mạng, reindex Chroma, thường vượt timeout 20s và bị kill giữa chừng mỗi lượt).
            import re
            m = re.search(r"Extracted:\s+(\d+)", res.stdout or "")
            if not m or int(m.group(1)) == 0:
                return 0
            # Refresh memory index if memory_loader.py exists
            loader = os.path.join(kl_home, "src", "memory_loader.py")
            if os.path.isfile(loader):
                subprocess.run([sys.executable, loader, "--export"], cwd=kl_home, capture_output=True, timeout=15)
            # Refresh Chroma vector sync if sync_knowledgelib.py exists
            syncer = os.path.join(kl_home, "src", "sync_knowledgelib.py")
            if not os.path.isfile(syncer):
                syncer = os.path.join(kl_home, "scripts", "sync_knowledgelib.py")
            if os.path.isfile(syncer):
                subprocess.run([sys.executable, syncer], cwd=kl_home, capture_output=True, timeout=20)
            print("[harness R21 self-docs-sync] Đã đồng bộ self-docs vào KnowledgeLib tập trung & cập nhật vector index.")
    except Exception:
        pass
    return 0




def main():
    ev = sys.argv[1] if len(sys.argv) > 1 else ""
    fn = {"stop": m_stop, "audit": m_audit, "session": m_session, "docs": m_docs,
          "session-end": m_session_end, "knowledgelib": m_knowledgelib,
          "knowledgelib-sync": m_knowledgelib_sync,
          "browser-guard": m_browser_guard}.get(ev)
    try:
        sys.exit(fn() if fn else 0)
    except Exception:
        sys.exit(0)


if __name__ == "__main__":
    main()

