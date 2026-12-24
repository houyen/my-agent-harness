#!/usr/bin/env bash
# Regression tests cho bin/agy-hook.py (PreToolUse của Antigravity CLI).
# Các lệnh dưới đây chỉ là chuỗi đưa vào hàm phân loại, không lệnh nào được chạy.
set -uo pipefail
cd "$(dirname "$0")" || exit 1
HARNESS_NO_DECISIONS=1 python3 - <<'PY'
import importlib, json, os, subprocess, sys
sys.path.insert(0, "bin")
os.environ.pop("HARNESS_ALLOW_SYSTEM_BROWSER", None)
hook = importlib.import_module("agy-hook")
fails = total = 0

def check(label, got, want):
    global fails, total
    total += 1
    if got != want:
        fails += 1
        print(f"  NO  {label!r}: got={got} want={want}")

def verdict(tool, args):
    hit = hook.decide({"toolCall": {"name": tool, "args": args}})
    return hit[1] if hit else None

NV, RH, CL, EV, BR = "git-no-verify", "git-reset-hard", "git-clean", "env-read", "orca-browser-only"
for want, cmds in {
    NV: ["git commit --no-verify -m x", "git commit -nm x", "git commit -anm x", "git commit -m x -n",
         "git -C /p commit -n", "git push --no-verify", "rtk git push origin main --no-verify",
         "cd a && git push --no-verify", "git -c core.hooksPath=/dev/null push", "bash -lc 'git push --no-verify'",
         "FOO=1 git commit --no-verify", "git add a\ngit commit --no-verify -m x", "git commit \\\n --no-verify"],
    RH: ["git reset --hard", "git reset --hard HEAD~1", "git -C /p reset --hard", "(git reset --hard)",
         "x=$(git reset --hard)", "if true; then git reset --hard; fi", "bash <<EOF\ngit reset --hard\nEOF",
         "sudo -n git reset --hard", "/usr/bin/git reset --hard", "true;git reset --hard"],
    CL: ["git clean -fd", "git clean -xfd .", "rtk git clean -f"],
    EV: ["cat .env", "head -5 ./app/.env.local", "grep KEY .env", "grep -A 3 KEY .env", "sed -n 1p .env",
         "rtk read .env", "cat < .env", "cat .env | wc -l", "cat .env*", "cat '/a b/.env'", "awk -F= '{print $1}' .env"],
    BR: ["open https://example.com", "xdg-open x.html"],
    None: ["git status", "git commit -m 'docs: explain git reset --hard and --no-verify'", "git commit -m -n",
           "git commit -am 'fix: never cat .env'", "git push -n origin main", "git push --force origin feat",
           "git reset --soft HEAD~1", "git reset HEAD a", "git clean -n", "git clean -nfd", "git log -n 5",
           "git commit -uno -m x", "git commit -Snone -m x", "git commit -m x -- -n",
           "cat .env.example", "cp .env.example .env", "source .env && npm start", "grep .env .gitignore",
           "grep -rn '\\.env' src", "cat .envrc", "echo 'git reset --hard'", "ls -la .env", "echo A=1 > .env",
           "cat > doc.md <<'EOF'\ngit reset --hard\ncat .env\nEOF", "echo \"it's", "", "npm test 2>&1 | tail -5",
           "moli fetch https://example.com --dump markdown"],
}.items():
    for cmd in cmds:
        check(cmd, verdict("run_command", {"CommandLine": cmd}), want)
check("view .env", verdict("view_file", {"AbsolutePath": "/r/.env"}), EV)
check("grep_search .env", verdict("grep_search", {"SearchPath": "/r/.env.local", "Query": "x"}), EV)
check("view .env.example", verdict("view_file", {"AbsolutePath": "/r/.env.example"}), None)
check("write .env", verdict("write_to_file", {"TargetFile": "/r/.env"}), None)

def run(stdin):
    p = subprocess.run([sys.executable, "bin/agy-hook.py"], input=stdin, capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout)["decision"], bool(p.stderr)

def event(cmd):
    return json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": cmd}}, "hookEventName": "PreToolUse"})

check("CLI deny", run(event("git reset --hard")), (0, "deny", False))
check("CLI không ý kiến: ask, không allow", run(event("ls")), (0, "ask", False))
check("JSON hỏng: fail-open", run("{"), (0, "ask", True))
check("payload thiếu toolCall: fail-open", run("{}"), (0, "ask", True))
print(f"test-agy: {total - fails}/{total} PASS")
sys.exit(1 if fails else 0)
PY
