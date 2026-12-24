#!/usr/bin/env python3
"""Adapter PreToolUse cho Antigravity CLI (agy): stdin JSON camelCase → stdout {"decision", "reason"}.

Chặn: vượt git hook (--no-verify, commit -n, -c core.hooksPath), git reset --hard, git clean,
đọc nội dung .env, và mở trình duyệt hệ thống (R22, dùng chung engine với hook Claude/Codex).

Đây là lớp nhắc cho cách gọi thường gặp, KHÔNG phải ranh giới bảo mật: script Python tự mở .env,
alias hay lệnh nằm trong $(...) có nháy vẫn lọt. Force-push do ~/.githooks/pre-push và ruleset GitHub gác.

Không có ý kiến → "ask" (theo toolPermission của người dùng), không trả "allow" vì "allow" tự duyệt lệnh.
Mọi lỗi → fail-open, cũng trả "ask" và ghi stderr.
"""
import importlib
import json
import os
import re
import shlex
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT.endswith(os.path.join("harness", "poc-vendor-neutral")):   # bản cài trong dự án → sổ ở gốc dự án
    ROOT = os.path.dirname(os.path.dirname(ROOT))
ASK_USER = " Dừng và hỏi người dùng, không tìm cách khác để vượt."

WRAPPERS = {"sudo", "env", "command", "nohup", "exec", "time", "builtin", "rtk", "proxy", "xargs",
            "then", "do", "else", "if", "while", "until", "!", "{"}
SHELLS = {"bash", "sh", "zsh", "dash"}
ASSIGN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\+?=")
HEREDOC = re.compile(r"(<<-?[ \t]*(['\"]?)([A-Za-z_]\w*)\2[^\n]*\n)(.*?)(^[ \t]*\3[ \t]*$|\Z)", re.S | re.M)
PUNCT = ";&|()<>\n"

GIT_VALUE_OPTS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env"}
VERIFY_CMDS = {"commit", "push", "merge", "rebase", "am", "cherry-pick"}
COMMIT_VALUE_LETTERS = "mFCctuS"
COMMIT_NEXT_VALUE = "mFCct"   # -u và -S chỉ nhận giá trị viết liền
COMMIT_VALUE_LONG = {"--message", "--file", "--author", "--date", "--template", "--trailer",
                     "--reuse-message", "--reedit-message", "--fixup", "--squash", "--cleanup"}

ENV_FILE = re.compile(r"\.env(?:[.*?].*)?", re.I)
ENV_SAFE = (".example", ".sample", ".template", ".dist", ".schema")
READERS = {"cat", "bat", "head", "tail", "less", "more", "nl", "tac", "strings", "xxd", "od", "hexdump",
           "base64", "cut", "sort", "uniq", "diff", "read", "type"}
PATTERN_READERS = {"grep", "egrep", "fgrep", "rg", "sed", "awk"}   # đối số đầu là mẫu, không phải file


def segments(cmd):
    """Tách lệnh thành (các token, các file bị đọc bằng '<'). Nháy được giữ nguyên nghĩa shell."""
    # Thân heredoc là dữ liệu, trừ khi được đưa vào shell (bash <<EOF).
    def drop_body(m):
        line = cmd[cmd.rfind("\n", 0, m.start()) + 1:m.start()]
        return m.group(0) if re.search(r"\b(?:ba|z|da)?sh\b[^|;&]*$", line) else m.group(1)
    text = HEREDOC.sub(drop_body, cmd).replace("\\\n", " ")
    lex = shlex.shlex(text, posix=True, punctuation_chars=PUNCT)
    lex.whitespace, lex.whitespace_split, lex.commenters = " \t\r", True, ""
    try:
        tokens = list(lex)
    except ValueError:          # nháy lệch: tách thô còn hơn bỏ qua
        tokens = re.findall(r"[;&|()<>\n]+|[^\s;&|()<>]+", text)
    current, reads, redirect = [], [], None
    for tok in tokens:
        if tok and all(ch in PUNCT for ch in tok):
            if set(tok) <= set("<>&") and ("<" in tok or ">" in tok):
                redirect = tok
                continue
            yield current, reads
            current, reads, redirect = [], [], None
        elif redirect:
            if redirect == "<":
                reads.append(tok)
            redirect = None
        else:
            current.append(tok)
    yield current, reads


def strip_wrappers(tokens):
    wrapped = False
    while tokens:
        if os.path.basename(tokens[0]) in WRAPPERS:
            wrapped = True
        elif not (ASSIGN.match(tokens[0]) or (wrapped and tokens[0].startswith("-"))):
            break
        tokens = tokens[1:]
    return tokens


def is_env_file(path):
    name = os.path.basename(str(path).rstrip("/")).lower()
    return bool(ENV_FILE.fullmatch(name)) and not name.endswith(ENV_SAFE)


def commit_skips_verify(args):
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--":
            return False
        if arg in COMMIT_VALUE_LONG:
            i += 1
        elif re.fullmatch(r"-[A-Za-z].*", arg, re.S):
            for pos, letter in enumerate(arg[1:], 1):
                if letter == "n":
                    return True
                if letter in COMMIT_VALUE_LETTERS:
                    if letter in COMMIT_NEXT_VALUE and pos == len(arg) - 1:
                        i += 1
                    break
        elif arg.startswith("--no-veri"):
            return True
        i += 1
    return False


def check_git(args):
    while args and args[0].startswith("-"):
        value = args[1] if args[0] in GIT_VALUE_OPTS and len(args) > 1 else ""
        if args[0] in ("-c", "--config-env") and value.lower().startswith("core.hookspath"):
            return "git-no-verify", "Không đổi core.hooksPath để vượt git hook."
        args = args[2:] if args[0] in GIT_VALUE_OPTS else args[1:]
    if not args:
        return None
    sub, rest = args[0], args[1:]
    options = rest[:rest.index("--")] if "--" in rest else rest
    if sub == "commit":
        skips = commit_skips_verify(rest)
    else:
        skips = sub in VERIFY_CMDS and any(o.startswith("--no-veri") for o in options)
    if skips:
        return "git-no-verify", "Không dùng --no-verify: git hook đang quét secret và bảo vệ nhánh chính."
    if sub == "reset" and any(len(o) > 3 and "--hard".startswith(o) for o in options):
        return "git-reset-hard", "git reset --hard xoá thay đổi chưa commit."
    if sub == "clean" and not any(o == "--dry-run" or re.fullmatch(r"-[a-zA-Z]*n[a-zA-Z]*", o) for o in options):
        return "git-clean", "git clean xoá file chưa track, không khôi phục được (git clean -n để xem trước)."
    return None


ENV_REASON = ("env-read", "Không đọc nội dung .env vì secret sẽ vào ngữ cảnh và log. "
                          "Xem .env.example để biết tên biến.")


def check_command(cmd, depth=0):
    """Trả (tên luật, lý do) hoặc None."""
    if depth > 3:
        return None
    for tokens, reads in segments(cmd):
        if any(is_env_file(p) for p in reads):
            return ENV_REASON
        tokens = strip_wrappers(tokens)
        if not tokens:
            continue
        head, args = os.path.basename(tokens[0]), tokens[1:]
        hit = None
        if head == "git":
            hit = check_git(args)
        elif head == "eval":
            hit = check_command(" ".join(args), depth + 1)
        elif head in SHELLS:
            for i, arg in enumerate(args[:-1]):
                if re.fullmatch(r"-[a-zA-Z]*c[a-zA-Z]*", arg):
                    hit = check_command(args[i + 1], depth + 1)
                    break
        elif head in READERS or head in PATTERN_READERS:
            files = [a for a in args if not a.startswith("-")]
            if head in PATTERN_READERS:
                files = files[1:]
            if any(is_env_file(f) for f in files):
                hit = ENV_REASON
        if hit:
            return hit
    return None


def decide(event):
    """Trả (rule, tên, lý do) hoặc None."""
    call = event["toolCall"]
    name, args = call["name"], call.get("args") or {}
    if name == "run_command":
        cmd = args["CommandLine"]
        if not isinstance(cmd, str):
            raise ValueError("CommandLine phải là chuỗi")
        if os.environ.get("HARNESS_ALLOW_SYSTEM_BROWSER") != "1":
            events = importlib.import_module("harness-events")
            if events._is_system_browser_cmd(cmd):
                return "R22", "orca-browser-only", "Không mở trình duyệt hệ thống. " + events.R22_GUIDANCE
        hit = check_command(cmd)
        if hit:
            return "AGY", hit[0], hit[1] + ASK_USER
    elif any(is_env_file(args[k]) for k in ("AbsolutePath", "SearchPath") if isinstance(args.get(k), str)):
        return "AGY", ENV_REASON[0], ENV_REASON[1] + ASK_USER
    return None


def record(event, rule, name):
    """Ghi vào sổ của harness, không ghi vào repo đang mở (hook này chạy toàn máy). Fail-open."""
    try:
        import harness_audit
        args = event["toolCall"].get("args") or {}
        subject = args.get("CommandLine") or args.get("AbsolutePath") or args.get("SearchPath") or ""
        harness_audit.record_decision(rule, name, "agy:" + event["toolCall"]["name"], args, None,
                                      __file__, root=ROOT, subject=subject)
    except Exception:
        pass


def main():
    out = {"decision": "ask"}
    try:
        event = json.load(sys.stdin)
        hit = decide(event)
        if hit:
            rule, name, reason = hit
            out = {"decision": "deny", "reason": f"[harness {rule} {name}] {reason}"}
            record(event, rule, name)
    except Exception as exc:
        print(f"agy-hook: fail-open: {type(exc).__name__}: {exc}", file=sys.stderr)
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
