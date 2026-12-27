#!/usr/bin/env bash
# Test bin/profile.py trên HOME tạm: cài hai lần (lần hai không đổi gì), check bắt symlink chết,
# override lệch và hook llmwiki cũ; context chạy được.
set -uo pipefail
unset REAL_HOME AGY_PROFILE_DIR AGY2_PROFILE_DIR AGY_PROFILES_CONF AGY_BIN_DIR AGY_PROFILES_ROOT AGY_SECURITY_BIN GIT_CONFIG_COUNT AGENT_HANDOFF_CMD
cd "$(dirname "$0")"
REPO="$PWD"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/profile-test.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT
export HOME="$TMP/home"; mkdir -p "$HOME/.claude"
PRIV="$TMP/private"
PASS=0; FAIL=0
ok(){ if eval "$2"; then PASS=$((PASS+1)); echo "  ok  $1"; else FAIL=$((FAIL+1)); echo "  NO  $1"; fi; }

# repo riêng giả: đủ mọi skill private trong profile
python3 - "$PRIV" <<'PY'
import json, sys
from pathlib import Path
spec = json.loads(Path("profiles/default/skills.json").read_text())
for n in spec["private"]:
    d = Path(sys.argv[1]) / "skills" / n
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(f"---\nname: {n}\ndescription: test {n}\n---\n")
PY
# settings có sẵn: một khoá của user + một hook llmwiki cũ + một hook khác phải giữ
cat > "$HOME/.claude/settings.json" <<'JSON'
{"statusLine": {"type": "command", "command": "echo hi"},
 "permissions": {"allow": ["Bash(ls *)"], "defaultMode": "auto", "deny": ["Bash(my-own *)", "Bash(git clean *)"]},
 "hooks": {"SessionStart": [{"hooks": [
   {"type": "command", "command": "if [ -f \"$X/llmwiki/.harness-stamp\" ]; then python3 \"$HOME/.claude/harness/hooks/session_start.py\"; fi"},
   {"type": "command", "command": "echo keep-me"}]}]}}
JSON

out1="$(python3 bin/profile.py install --private "$PRIV" 2>&1)"
ok "lần 1 có thay đổi" '[[ "$out1" == *"link propose"* ]]'
ok "lần 1 gỡ hook cũ" '[[ "$out1" == *"gỡ hook llmwiki cũ"* ]]'
ok "skill public là symlink về repo" '[ "$(readlink "$HOME/.claude/skills/plan")" = "$REPO/skills/plan" ]'
ok "skill riêng là symlink về repo riêng" '[ -L "$HOME/.claude/skills/timeline" ] && [ -f "$HOME/.claude/skills/timeline/SKILL.md" ]'
ok "giữ khoá user statusLine" 'grep -q "echo hi" "$HOME/.claude/settings.json"'
ok "giữ hook khác" 'grep -q "keep-me" "$HOME/.claude/settings.json"'
ok "hết hook llmwiki" '! grep -q "harness-stamp" "$HOME/.claude/settings.json"'
ok "có sao lưu settings" 'ls "$HOME"/.claude/profile-backups/*/settings.json >/dev/null 2>&1'
ok "cài hook gợi ý skill, giữ hook khác" 'grep -q "bin/skill-hint.py" "$HOME/.claude/settings.json" && grep -q "keep-me" "$HOME/.claude/settings.json"'
ok "deny: thêm rule của profile, giữ rule và khoá permissions của user, không trùng" 'python3 - "$HOME" <<"PY"
import json, sys
p = json.load(open(sys.argv[1] + "/.claude/settings.json"))["permissions"]
want = json.load(open("profiles/default/permissions.json"))["deny"]
assert p["allow"] == ["Bash(ls *)"] and p["defaultMode"] == "auto"
assert p["deny"][0] == "Bash(my-own *)" and set(p["deny"]) == {"Bash(my-own *)", *want}
assert len(p["deny"]) == len(set(p["deny"]))
PY'
ok "deny: chặn force-push và --no-verify, chừa --force-with-lease" 'python3 - <<"PY"
import json
from fnmatch import fnmatchcase
pats = [r[5:-1] for r in json.load(open("profiles/default/permissions.json"))["deny"] if r.startswith("Bash(")]
hit = lambda c: any(fnmatchcase(c, p) for p in pats)
for pre in ("git", "rtk git", "git -C /x", "rtk git -C /x"):
    for tail in ("push --force", "push --force origin main", "push origin main --force", "push -f", "push origin -f main",
                 "push --no-verify", "commit --no-verify -m x", "commit -n -m x"):
        assert hit(f"{pre} {tail}"), (pre, tail)
    for tail in ("push", "push origin main", "push --force-with-lease origin main", "push -u origin fix-f", "commit -m x"):
        assert not hit(f"{pre} {tail}"), (pre, tail)
PY'
ok "chép CLAUDE.md" 'cmp -s "$HOME/.claude/CLAUDE.md" profiles/default/CLAUDE.md'
ok "link bin/agy-profile về profile" '[ "$(readlink "$HOME/.local/bin/agy-profile")" = "$REPO/profiles/default/bin/agy-profile" ] && [ -x "$HOME/.local/bin/agy-profile" ]'
ok "không tạo sẵn bin/agy2 khi chưa có conf" '[ ! -e "$HOME/.local/bin/agy2" ] && [ ! -L "$HOME/.local/bin/agy2" ]'

# Kiểm agy-profile sync + launcher (gỡ symlink agy2 cũ, backup mcp_config.json, gh wrapper, chống lồng profile)
mkdir -p "$HOME/.config/gh" "$HOME/.agents/skills/demo" "$HOME/.gemini/config" "$HOME/.gemini/antigravity-cli/skills/klib"
printf 'hosts\n' > "$HOME/.config/gh/hosts.yml"
printf '# demo skill\n' > "$HOME/.agents/skills/demo/SKILL.md"
printf '# global gemini\n' > "$HOME/.gemini/GEMINI.md"
printf '{"hooks":[]}\n' > "$HOME/.gemini/config/hooks.json"
printf '{"mcpServers":{"shared":{}}}\n' > "$HOME/.gemini/config/mcp_config.json"
printf '{"model":"seed-model","statusLine":{"type":"command","command":"echo sl"}}\n' > "$HOME/.gemini/antigravity-cli/settings.json"

# Giả lập symlink agy2 cũ + file mcp_config.json + keychain agy2.keychain-db sẵn trong worker2
ln -s "$REPO/profiles/default/bin/agy2" "$HOME/.local/bin/agy2"
mkdir -p "$HOME/.gemini-profiles/worker2/.gemini/config"
printf '{"mcpServers":{"old-local":{}}}\n' > "$HOME/.gemini-profiles/worker2/.gemini/config/mcp_config.json"
printf '[credential "https://github.com"]\n\thelper = !/nonexistent/real-gh auth git-credential\n' > "$HOME/.gitconfig"

if [ "$(uname -s)" = "Darwin" ] && [ -x /usr/bin/security ]; then
  mkdir -p "$HOME/.gemini-profiles/worker2/Library/Keychains" "$HOME/.gemini-profiles/worker2/Library/Preferences"
  HOME="$HOME/.gemini-profiles/worker2" /usr/bin/security create-keychain -p "" "$HOME/.gemini-profiles/worker2/Library/Keychains/agy2.keychain-db" >/dev/null 2>&1
  HOME="$HOME/.gemini-profiles/worker2" /usr/bin/security list-keychains -d user -s "$HOME/.gemini-profiles/worker2/Library/Keychains/agy2.keychain-db" >/dev/null 2>&1
  HOME="$HOME/.gemini-profiles/worker2" /usr/bin/security default-keychain -d user -s "$HOME/.gemini-profiles/worker2/Library/Keychains/agy2.keychain-db" >/dev/null 2>&1
fi

cat > "$HOME/.config/agy-profiles.conf" <<'CONF'
# Danh sách profile cục bộ
agy2 worker2
agy3
CONF

sync_out="$("$HOME/.local/bin/agy-profile" sync 2>&1)"
ok "sync gỡ symlink agy2 cũ và trỏ sang agy-profile" '[ "$(readlink "$HOME/.local/bin/agy2")" = "agy-profile" ] && [[ "$sync_out" == *"relink"* ]]'
ok "sync tạo symlink agy3 -> agy-profile" '[ "$(readlink "$HOME/.local/bin/agy3")" = "agy-profile" ]'
ok "sync lần 2 idempotent" '[[ "$("$HOME/.local/bin/agy-profile" sync 2>&1)" == *"up to date"* ]]'

# Tạo gh giả và agy giả trên HOME tạm
cat > "$HOME/.local/bin/gh" <<'SH'
#!/usr/bin/env bash
if [ "${1:-}" = "auth" ] && [ "${2:-}" = "git-credential" ] && [ "${3:-}" = "get" ]; then
  cat >/dev/null
  printf "protocol=https\nhost=github.com\nusername=fake-gh-user\npassword=fake-gh-pass-%s\n" "$(basename "$HOME")"
  exit 0
fi
printf "GH_HOME=%s GH_ARGS=%s\n" "$HOME" "$*"
SH
chmod +x "$HOME/.local/bin/gh"

cat > "$HOME/.local/bin/agy" <<'SH'
#!/usr/bin/env bash
case "${1:-}" in
  --call-gh)
    gh auth status
    ;;
  --call-nested)
    "$REAL_HOME/.local/bin/agy2" nested-ping
    ;;
  --dump-git-config)
    printf "COUNT=%s\n" "${GIT_CONFIG_COUNT:-unset}"
    i=0
    while [ "$i" -lt "${GIT_CONFIG_COUNT:-0}" ]; do
      kv="GIT_CONFIG_KEY_$i"
      vv="GIT_CONFIG_VALUE_$i"
      printf "%d:%s=%s\n" "$i" "${!kv-}" "${!vv-}"
      i=$((i + 1))
    done
    ;;
  --call-nested-git-config)
    "$REAL_HOME/.local/bin/agy2" --dump-git-config
    ;;
  --call-git-cred)
    printf "protocol=https\nhost=github.com\n\n" | git credential fill
    ;;
  *)
    printf "HOME=%s REAL_HOME=%s ARGS=%s\n" "$HOME" "${REAL_HOME:-}" "$*"
    ;;
esac
SH
chmod +x "$HOME/.local/bin/agy"

agy2_out="$("$HOME/.local/bin/agy2" login --status 2>&1)"
ok "agy2 cô lập HOME sang worker2 và export REAL_HOME" '[[ "$agy2_out" == *"HOME=$HOME/.gemini-profiles/worker2 REAL_HOME=$HOME ARGS=login --status"* ]]'
ok "agy2 link .agents và .config" '[ -L "$HOME/.gemini-profiles/worker2/.agents" ] && [ -L "$HOME/.gemini-profiles/worker2/.config" ]'
ok "agy2 link GEMINI.md và hooks.json" '[ -L "$HOME/.gemini-profiles/worker2/.gemini/GEMINI.md" ] && [ -L "$HOME/.gemini-profiles/worker2/.gemini/config/hooks.json" ]'
ok "agy2 backup mcp_config.json cũ trước khi link" '[ -L "$HOME/.gemini-profiles/worker2/.gemini/config/mcp_config.json" ] && grep -q "old-local" "$HOME/.gemini-profiles/worker2/.gemini/config"/mcp_config.json.bak.*'
ok "agy2 seed settings.json thành file riêng (1B)" '[ -f "$HOME/.gemini-profiles/worker2/.gemini/antigravity-cli/settings.json" ] && [ ! -L "$HOME/.gemini-profiles/worker2/.gemini/antigravity-cli/settings.json" ] && grep -q "seed-model" "$HOME/.gemini-profiles/worker2/.gemini/antigravity-cli/settings.json"'

gh_out="$("$HOME/.local/bin/agy2" --call-gh 2>&1)"
ok "gh wrapper chạy với HOME=REAL_HOME trong agy2" '[[ "$gh_out" == *"GH_HOME=$HOME GH_ARGS=auth status"* ]]'

# Hồi quy lỗi 1: GIT_CONFIG_* nối tiếp GIT_CONFIG_COUNT có sẵn, không trùng khi gọi lồng, và git credential fill chạy qua gh wrapper
gc_out="$(GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=user.keep GIT_CONFIG_VALUE_0=yes "$HOME/.local/bin/agy2" --dump-git-config 2>&1)"
ok "GIT_CONFIG_* nối tiếp GIT_CONFIG_COUNT có sẵn (không ghi đè)" '[[ "$gc_out" == *"COUNT=3"* && "$gc_out" == *"0:user.keep=yes"* && "$gc_out" == *"1:credential.https://github.com.helper="* && "$gc_out" == *"2:credential.https://github.com.helper=!gh auth git-credential"* ]]'
gc_nested="$(GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=user.keep GIT_CONFIG_VALUE_0=yes "$HOME/.local/bin/agy2" --call-nested-git-config 2>&1)"
ok "GIT_CONFIG_* gọi lồng không thêm trùng" '[[ "$gc_nested" == *"COUNT=3"* && "$gc_nested" == *"0:user.keep=yes"* ]]'
gcred_out="$("$HOME/.local/bin/agy2" --call-git-cred 2>&1)"
ok "git credential fill trong agy2 lấy credential qua gh wrapper (HOME=REAL_HOME)" '[[ "$gcred_out" == *"username=fake-gh-user"* && "$gcred_out" == *"password=fake-gh-pass-home"* ]]'

nested_out="$("$HOME/.local/bin/agy2" --call-nested 2>&1)"
ok "agy2 gọi agy2 không lồng profile" '[[ "$nested_out" == *"HOME=$HOME/.gemini-profiles/worker2 REAL_HOME=$HOME ARGS=nested-ping"* ]] && [ ! -e "$HOME/.gemini-profiles/worker2/.gemini-profiles" ]'

# Hồi quy lỗi 2: conf tồn tại nhưng parse lỗi → báo lỗi, exit != 0, không fallback, không tạo profile
printf 'agy4 bad extra tokens\n' > "$TMP/broken.conf"
ln -s "agy-profile" "$HOME/.local/bin/agy4"
broken_out="$(AGY_PROFILES_CONF="$TMP/broken.conf" "$HOME/.local/bin/agy4" ping 2>&1)"; broken_rc=$?
ok "conf lỗi: thoát khác 0, in lỗi, không tạo profile" '[ "$broken_rc" -ne 0 ] && [[ "$broken_out" == *"expected"* ]] && [ ! -e "$HOME/.gemini-profiles/worker4" ]'
rm -f "$HOME/.local/bin/agy4"

# Hồi quy lỗi 3: security lỗi → in cảnh báo rõ ra stderr, không thoát im lặng
if [ "$(uname -s)" = "Darwin" ]; then
  cat > "$TMP/fail-security" <<'SH'
#!/usr/bin/env bash
echo "simulated keychain failure" >&2
exit 1
SH
  chmod +x "$TMP/fail-security"
  sec_err_file="$TMP/sec.err"
  sec_out="$(AGY_SECURITY_BIN="$TMP/fail-security" "$HOME/.local/bin/agy2" ping 2>"$sec_err_file")"; sec_rc=$?
  sec_err="$(cat "$sec_err_file")"
  ok "security lỗi: in cảnh báo rõ ra stderr và không thoát im lặng" '[ "$sec_rc" -eq 0 ] && [[ "$sec_err" == *"warning: keychain"* && "$sec_err" == *"simulated keychain failure"* ]] && [[ "$sec_out" == *"ARGS=ping"* ]]'
fi

# Hồi quy lỗi 4: keychain theo profile, dùng lại keychain mặc định sẵn trong profile (worker2 giữ agy2.keychain-db)
# (đổi tên lệnh của một profile: conf riêng, vì một conf không được có hai lệnh cùng profile)
printf 'agy2-alt worker2\nagy3-alt worker3\n' > "$TMP/alt.conf"
ln -s agy-profile "$HOME/.local/bin/agy2-alt"; ln -s agy-profile "$HOME/.local/bin/agy3-alt"
agy2_alt_out="$(AGY_PROFILES_CONF="$TMP/alt.conf" "$HOME/.local/bin/agy2-alt" ping 2>&1)"
agy3_out="$("$HOME/.local/bin/agy3" ping 2>&1)"
agy3_alt_out="$(AGY_PROFILES_CONF="$TMP/alt.conf" "$HOME/.local/bin/agy3-alt" ping 2>&1)"
ok "đổi tên lệnh vẫn về đúng profile" '[[ "$agy2_alt_out" == *"HOME=$HOME/.gemini-profiles/worker2 "* && "$agy3_alt_out" == *"HOME=$HOME/.gemini-profiles/worker3 "* ]]'
ok "agy3 tự ánh xạ sang worker3" '[[ "$agy3_out" == *"HOME=$HOME/.gemini-profiles/worker3 REAL_HOME=$HOME ARGS=ping"* ]]'
if [ "$(uname -s)" = "Darwin" ] && [ -x /usr/bin/security ]; then
  ok "worker2 giữ nguyên agy2.keychain-db (kể cả khi lệnh đổi tên thành agy2-alt)" 'HOME="$HOME/.gemini-profiles/worker2" /usr/bin/security default-keychain -d user | grep -q "agy2.keychain-db" && [ ! -f "$HOME/.gemini-profiles/worker2/Library/Keychains/worker2.keychain-db" ] && [ ! -f "$HOME/.gemini-profiles/worker2/Library/Keychains/agy2-alt.keychain-db" ]'
  ok "worker3 tạo keychain theo tên profile worker3.keychain-db (không theo tên lệnh)" 'HOME="$HOME/.gemini-profiles/worker3" /usr/bin/security default-keychain -d user | grep -q "worker3.keychain-db" && [ ! -f "$HOME/.gemini-profiles/worker3/Library/Keychains/agy3.keychain-db" ] && [ ! -f "$HOME/.gemini-profiles/worker3/Library/Keychains/agy3-alt.keychain-db" ]'
fi

# Gỡ agy3/agy3-alt/agy2-alt khỏi conf: sync chỉ gỡ symlink bin/*, giữ nguyên thư mục worker3 và keychain
printf 'agy2 worker2\n' > "$HOME/.config/agy-profiles.conf"
prune_out="$("$HOME/.local/bin/agy-profile" sync 2>&1)"
ok "sync gỡ symlink agy3 đã bỏ khỏi conf" '[ ! -L "$HOME/.local/bin/agy3" ] && [ ! -L "$HOME/.local/bin/agy3-alt" ] && [[ "$prune_out" == *"unlink"* ]]'
ok "sync không bao giờ xóa thư mục worker3 hay keychain" '[ -d "$HOME/.gemini-profiles/worker3" ] && ( [ "$(uname -s)" != "Darwin" ] || [ -f "$HOME/.gemini-profiles/worker3/Library/Keychains/worker3.keychain-db" ] )'

if [ "$(uname -s)" = "Darwin" ] && [ -x /usr/bin/security ]; then
  HOME="$HOME/.gemini-profiles/worker2" /usr/bin/security delete-keychain "$HOME/.gemini-profiles/worker2/Library/Keychains/agy2.keychain-db" >/dev/null 2>&1 || true
  HOME="$HOME/.gemini-profiles/worker3" /usr/bin/security delete-keychain "$HOME/.gemini-profiles/worker3/Library/Keychains/worker3.keychain-db" >/dev/null 2>&1 || true
fi

# Hai lệnh trỏ cùng một profile = cùng một tài khoản → từ chối, kể cả khi profile là tên suy ra hoặc khác hoa/thường
for dup in 'agy2 worker2\nagy3 worker2\n' 'agy2\nagy3 worker2\n' 'agy2 worker2\nagy3 Worker2\n'; do
  printf "$dup" > "$TMP/dup.conf"
  dup_out="$(AGY_PROFILES_CONF="$TMP/dup.conf" "$HOME/.local/bin/agy-profile" sync 2>&1)"; dup_rc=$?
  ok "conf trùng profile bị từ chối: ${dup//\\n/ | }" '[ "$dup_rc" -ne 0 ] && [[ "$dup_out" == *"dup.conf:2: profile"*"already used"* ]]'
done

# board-sync với agent-handoff giả (HOME tạm): ghi lại mọi lệnh gọi, giữ danh sách trong file JSON riêng
BS="$TMP/board"; mkdir -p "$BS"
cat > "$BS/fake-handoff" <<'PY'
#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
here = Path(__file__).parent
state, args = here / "state.json", sys.argv[1:]
with open(here / "calls.log", "a") as f:
    f.write(f"HOME={os.environ['HOME']} {' '.join(args)}\n")
agents = json.loads(state.read_text())
if args[:2] == ["agent", "list"]:
    print(json.dumps({"ok": True, "result": {"agents": agents}}))
elif args[:2] == ["agent", "add"]:
    o = dict(zip(args[2::2], args[3::2]))
    if o["--name"] in [a["name"] for a in agents] or (here / "fail-add").exists():
        print(json.dumps({"ok": False, "error": {"code": "invalid_input", "message": "add refused"}}), file=sys.stderr)
        sys.exit(2)
    agents.append({"name": o["--name"], "pool": o.get("--pool"), "enabled": True})
    state.write_text(json.dumps(agents))
    print(json.dumps({"ok": True, "result": agents[-1]}))
else:
    sys.exit(2)
PY
chmod +x "$BS/fake-handoff"
board_reset(){ printf '%s' "$1" > "$BS/state.json"; : > "$BS/calls.log"; }
board_sync(){ AGY_PROFILES_CONF="$BS/conf" AGENT_HANDOFF_CMD="python3 $BS/fake-handoff" "$HOME/.local/bin/agy-profile" board-sync "$@" 2>&1; }
printf 'agy2 worker2\nagy3 worker3\n' > "$BS/conf"
add_line(){ echo "HOME=$HOME agent add --name $1 --agent-cli antigravity --launch terminal --terminal-title $1 --launch-command $1 --preset antigravity --pool antigravity"; }

board_reset '[{"name":"agy2","pool":"antigravity","enabled":true,"blocks":{"*":{"cause":"quota"}}}]'
cp "$BS/state.json" "$BS/before.json"
b_out="$(board_sync --dry-run)"; b_rc=$?
ok "board-sync --dry-run in việc sẽ làm, không gọi agent add" '[ "$b_rc" -eq 0 ] && [[ "$b_out" == *"[dry-run] add board profile agy "* && "$b_out" == *"[dry-run] add board profile agy3 "* ]] && ! grep -q "agent add" "$BS/calls.log" && cmp -s "$BS/state.json" "$BS/before.json"'
b_out="$(board_sync)"; b_rc=$?
ok "board-sync thêm agy và agy3 với đủ cờ" '[ "$b_rc" -eq 0 ] && grep -qxF -- "$(add_line agy)" "$BS/calls.log" && grep -qxF -- "$(add_line agy3)" "$BS/calls.log"'
ok "board-sync bỏ qua agy2 đã có, giữ trạng thái tạm dừng, không --replace" '! grep -q -- "--name agy2 " "$BS/calls.log" && ! grep -q -- "--replace" "$BS/calls.log" && grep -q "\"cause\": \"quota\"" "$BS/state.json"'
cp "$BS/state.json" "$BS/before.json"; : > "$BS/calls.log"
b_out="$(board_sync)"; b_rc=$?
ok "board-sync lần 2 không đổi gì" '[ "$b_rc" -eq 0 ] && [[ "$b_out" == *"board up to date"* ]] && cmp -s "$BS/state.json" "$BS/before.json" && [ "$(wc -l < "$BS/calls.log" | tr -d " ")" = 1 ]'

board_reset '[]'
( export HOME="$HOME/.gemini-profiles/worker2"; board_sync >/dev/null )
ok "board-sync gọi từ trong phiên agy2 vẫn dùng HOME thật" '! grep -q "gemini-profiles" "$BS/calls.log" && grep -qxF -- "$(add_line agy3)" "$BS/calls.log"'

long="$(printf 'a%.0s' {1..41})"
board_reset '[]'; printf 'agy.x px\nAgy5 p5\n%s plong\nagy-ok pok\n' "$long" > "$BS/conf"
b_out="$(board_sync)"; b_rc=$?
ok "board-sync báo và bỏ qua tên không hợp lệ, vẫn thêm tên hợp lệ" '[ "$b_rc" -eq 0 ] && [[ "$b_out" == *"skip '"'agy.x'"'"* && "$b_out" == *"skip '"'Agy5'"'"* && "$b_out" == *"skip '"'\$long'"'"* ]] && [ "$(grep -c "agent add" "$BS/calls.log")" = 2 ] && grep -qxF -- "$(add_line agy-ok)" "$BS/calls.log"'

printf 'agy2 worker2\n' > "$BS/conf"
board_reset '[{"name":"agy","pool":"antigravity"},{"name":"agy2","pool":"antigravity"},{"name":"agy9","pool":"antigravity","enabled":true},{"name":"agy8","pool":"antigravity","enabled":false},{"name":"work-claude","pool":null,"enabled":true}]'
b_out="$(board_sync)"; b_rc=$?
ok "board-sync chỉ gợi ý disable hồ sơ antigravity thừa đang bật" '[ "$b_rc" -eq 0 ] && [[ "$b_out" == *"agent disable --name agy9"* && "$b_out" != *"agy8"* && "$b_out" != *"work-claude"* ]] && [ "$(cut -d" " -f2- "$BS/calls.log")" = "agent list" ]'

board_reset '[]'; : > "$BS/fail-add"
b_out="$(board_sync)"; b_rc=$?; rm -f "$BS/fail-add"
ok "board-sync báo lỗi khi agent add thất bại" '[ "$b_rc" -ne 0 ] && [[ "$b_out" == *"could not add board profile '"'agy2'"'"*"add refused"* ]]'
b_out="$(AGY_PROFILES_CONF="$BS/conf" AGENT_HANDOFF_CMD="echo not-json" "$HOME/.local/bin/agy-profile" board-sync 2>&1)"; b_rc=$?
ok "board-sync không thêm gì khi không đọc được danh sách" '[ "$b_rc" -ne 0 ] && [[ "$b_out" == *"nothing added"* ]]'

for miss in "$BS/khong-co" "python3 -m agent_handoff_khong_co"; do
  b_out="$(AGY_PROFILES_CONF="$BS/conf" AGENT_HANDOFF_CMD="$miss" "$HOME/.local/bin/agy-profile" board-sync 2>&1)"; b_rc=$?
  ok "board-sync thiếu CLI (${miss##*/}): một dòng, thoát 0" '[ "$b_rc" -eq 0 ] && [[ "$b_out" == *"not found"* ]] && [ "$(printf "%s\n" "$b_out" | wc -l | tr -d " ")" = 1 ]'
done
ok "board-sync không đụng ~/.agent-handoff" '[ ! -e "$HOME/.agent-handoff" ]'

ok "hook gợi ý chỉ một bản" '[ "$(grep -c "bin/skill-hint.py" "$HOME/.claude/settings.json")" -eq 1 ]'
out2="$(python3 bin/profile.py install --private "$PRIV" 2>&1)"
ok "lần 2 không đổi gì" '[[ "$out2" == *"không có gì thay đổi"* ]]'

python3 bin/profile.py check --private "$PRIV" --json > "$TMP/c0.json"
ok "check sạch không có lỗi skill/settings" '! grep -qE "symlink chết|lệch khoá|chưa link|hook llmwiki" "$TMP/c0.json"'

ln -s "$TMP/khong-co" "$HOME/.claude/skills/dangling"
python3 - <<'PY'
import json, os
p = os.path.join(os.environ["HOME"], ".claude/settings.json")
d = json.load(open(p)); d["skillOverrides"]["propose"] = "on"; json.dump(d, open(p, "w"))
PY
out3="$(python3 bin/profile.py check --private "$PRIV" 2>&1)"; rc3=$?
ok "check rc khác 0" '[ "$rc3" -ne 0 ]'
ok "check báo symlink chết" '[[ "$out3" == *"symlink chết"* ]]'
ok "check báo override lệch" '[[ "$out3" == *"lệch khoá skillOverrides"* ]]'

out4="$(python3 bin/harness-doctor.py --profile default --private "$PRIV" 2>&1)"
ok "doctor có khối Hồ sơ" '[[ "$out4" == *"── Hồ sơ ──"* && "$out4" == *"symlink chết"* ]]'

out5="$(python3 bin/profile.py install --private "$PRIV" 2>&1)"
ok "install sửa lại được" '[[ "$out5" == *"gỡ symlink chết dangling"* ]] && [ ! -e "$HOME/.claude/skills/dangling" ]'

python3 - "$HOME" <<'PY'
import json, sys
p = sys.argv[1] + "/.claude/settings.json"
d = json.load(open(p)); d["hooks"]["UserPromptSubmit"].append({"hooks": [{"type": "command", "command": "echo after-hint"}]}); json.dump(d, open(p, "w"))
PY
out_order="$(python3 bin/profile.py install --private "$PRIV" 2>&1)"
ok "hook khác đứng sau hook gợi ý: không báo thay đổi giả" '[[ "$out_order" == *"không có gì thay đổi"* ]]'

ctx="$(python3 bin/profile.py context --private "$PRIV" 2>&1)"
ok "context in tổng" '[[ "$ctx" == *"Tổng phần profile nạp đầu phiên"* ]]'

out6="$(bash install.sh --profile default --private "$PRIV" --dry-run 2>&1)"
ok "install.sh --profile chạy được" '[[ "$out6" == *"không có gì thay đổi"* ]]'

# Hồ sơ cá nhân ở repo riêng: file có thì thắng, file thiếu lấy từ profiles/default
H2="$TMP/home2"; PP="$TMP/private2"; mkdir -p "$H2" "$PP/profiles/mine/bin"
printf '@RTK.md\nMY OWN RULES\n' > "$PP/profiles/mine/CLAUDE.md"
printf '{"theme": "mine"}\n' > "$PP/profiles/mine/settings.json"
printf '#!/bin/sh\necho mine\n' > "$PP/profiles/mine/bin/my-tool"; chmod +x "$PP/profiles/mine/bin/my-tool"
HOME="$H2" python3 bin/profile.py install --profile mine --private "$PP" >/dev/null 2>&1
ok "hồ sơ riêng: CLAUDE.md lấy từ repo riêng" 'cmp -s "$H2/.claude/CLAUDE.md" "$PP/profiles/mine/CLAUDE.md"'
ok "hồ sơ riêng: file thiếu lấy từ default" 'cmp -s "$H2/.claude/RTK.md" profiles/default/RTK.md'
ok "hồ sơ riêng: settings thay hẳn, không gộp" 'grep -q "\"theme\": \"mine\"" "$H2/.claude/settings.json" && ! grep -q skillOverrides "$H2/.claude/settings.json"'
ok "hồ sơ riêng có settings.json vẫn nhận deny của default" 'grep -q "git push --force" "$H2/.claude/settings.json"'
python3 - "$H2" <<'PY'
import json, sys
p = sys.argv[1] + "/.claude/settings.json"
d = json.load(open(p)); d["permissions"]["deny"].remove("Bash(git push --force)"); json.dump(d, open(p, "w"))
PY
ok "check báo khi thiếu rule deny" '[[ "$(HOME="$H2" python3 bin/profile.py check --profile mine --private "$PP" 2>&1)" == *"thiếu 1 rule permissions.deny"* ]]'
HOME="$H2" python3 bin/profile.py install --profile mine --private "$PP" >/dev/null 2>&1
printf '{"permissions": {"allow": ["Bash(ls *)"]}}\n' > "$PP/profiles/mine/settings.json"
HOME="$H2" python3 bin/profile.py install --profile mine --private "$PP" >/dev/null 2>&1
ok "profile tự đặt permissions: vẫn giữ deny, check không báo lệch" 'grep -q "git push --force" "$H2/.claude/settings.json" && [[ "$(HOME="$H2" python3 bin/profile.py check --profile mine --private "$PP" 2>&1)" != *"permissions"* ]]'
printf '{"theme": "mine"}\n' > "$PP/profiles/mine/settings.json"
ok "hồ sơ riêng: có bin của cả hai lớp" '[ "$(readlink "$H2/.local/bin/my-tool")" = "$(cd "$PP" && pwd -P)/profiles/mine/bin/my-tool" ] && [ "$(readlink "$H2/.local/bin/agy-profile")" = "$REPO/profiles/default/bin/agy-profile" ]'
ok "hồ sơ riêng: MAH_PRIVATE_DIR thay cho --private" '[[ "$(HOME="$H2" MAH_PRIVATE_DIR="$PP" python3 bin/profile.py install --profile mine 2>&1)" == *"không có gì thay đổi"* ]]'
ok "hồ sơ riêng: context đếm cả RTK.md của default" 'HOME="$H2" python3 bin/profile.py context --profile mine --private "$PP" >/dev/null'
miss_out="$(HOME="$H2" python3 bin/profile.py check --profile mine 2>&1)"; miss_rc=$?
ok "thiếu repo riêng: báo rõ cách trỏ tới, không cài nhầm default" '[ "$miss_rc" -ne 0 ] && [[ "$miss_out" == *"MAH_PRIVATE_DIR"* ]]'

echo; echo "TỔNG: $((PASS+FAIL)) test · $PASS PASS · $FAIL FAIL"
[ "$FAIL" -eq 0 ]
