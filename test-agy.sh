#!/usr/bin/env bash
# Regression tests cho bin/agy-hook.py (PreToolUse của Antigravity CLI).
# Các lệnh dưới đây chỉ là chuỗi đưa vào hàm phân loại, không lệnh nào được chạy.
set -uo pipefail
cd "$(dirname "$0")" || exit 1
HARNESS_NO_DECISIONS=1 python3 - <<'PY' || exit 1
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

echo "── install/uninstall theo dự án ──"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/agy-test.XXXXXX")"; trap 'rm -rf "$TMP"' EXIT
F=0; N=0
ok(){ N=$((N+1)); if eval "$2"; then echo "  ok  $1"; else F=$((F+1)); echo "  NO  $1"; fi; }
same(){ python3 -c 'import json,sys; sys.exit(json.load(open(sys.argv[1])) != json.load(open(sys.argv[2])))' "$1" "$2"; }
A="$TMP/a"; B="$TMP/b"; C="$TMP/c"; D="$TMP/d"; mkdir -p "$A/.agents" "$B" "$C/.agents" "$D/.agents"
echo '{"lint":{"PostToolUse":[{"matcher":"run_command","hooks":[{"command":"true"}]}]}}' > "$A/.agents/hooks.json"
cp "$A/.agents/hooks.json" "$TMP/orig.json"
echo '{"on_wakeup":[]}' > "$C/.agents/hooks.json"
echo '{hỏng' > "$D/.agents/hooks.json"
# Các dự án độc lập nhau nên cài song song. A không ép vendor để kiểm tự dò.
bash install.sh "$A" --no-verify >"$TMP/a.log" 2>&1 &
bash install.sh "$B" --vendor antigravity --no-verify --no-hooks >"$TMP/b.log" 2>&1 &
bash install.sh "$C" --vendor antigravity --no-verify >"$TMP/c.log" 2>&1 &
bash install.sh "$D" --vendor antigravity --no-verify >"$TMP/d.log" 2>&1 &
wait
H="$A/.agents/hooks.json"
ok "tự dò và gộp, giữ hook cũ" 'python3 -c "import json,sys; sys.exit(sorted(json.load(open(sys.argv[1]))) != [\"harness-guard\",\"lint\"])" "$H"'
ok "--no-hooks: không tạo .agents/hooks.json" '[ ! -e "$B/.agents/hooks.json" ]'
ok "khóa sai schema: có cảnh báo" 'grep -q "on_wakeup.*sai schema" "$TMP/c.log"'
ok "JSON hỏng: giữ nguyên file, vẫn cài xong phần khác" '[ "$(cat "$D/.agents/hooks.json")" = "{hỏng" ] && [ -f "$D/.github/workflows/harness.yml" ]'
cp "$H" "$TMP/once.json"; bash install.sh "$A" --vendor antigravity --no-verify >/dev/null 2>&1
ok "cài lại không đổi byte nào" 'cmp -s "$H" "$TMP/once.json"'
CMD="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["harness-guard"]["PreToolUse"][0]["hooks"][0]["command"])' "$H")"
call(){ (cd "$A/.agents" && printf '%s' '{"toolCall":{"name":"run_command","args":{"CommandLine":"cat .env"}}}' | sh -c "$CMD"); }
ok "lệnh đã cài chặn thật, chạy từ .agents/" 'call | grep -q "\"deny\""'
ok "sổ chặn nằm ở gốc dự án" 'grep -q env-read "$A/.claude/audit/decisions.jsonl" && [ ! -e "$A/harness/poc-vendor-neutral/.claude" ]'
mv "$A/harness/poc-vendor-neutral/bin/agy-hook.py" "$TMP/away.py"
ok "thiếu script: fail-open với JSON hợp lệ" 'call | python3 -c "import json,sys; sys.exit(json.load(sys.stdin) != {\"decision\": \"ask\"})"'
bash uninstall.sh "$A" >/dev/null 2>&1
ok "uninstall trả hooks.json về như cũ" 'same "$H" "$TMP/orig.json"'
mkdir -p "$B/.agents"; python3 gen-converters.py --merge-agy-hooks "$B/.agents/hooks.json"; bash uninstall.sh "$B" >/dev/null 2>&1
ok "uninstall xoá file nếu chỉ có hook harness" '[ ! -e "$B/.agents/hooks.json" ]'
printf 'TỔNG install: %d test · %d PASS · %d FAIL\n' "$N" "$((N-F))" "$F"
[ "$F" = 0 ]
