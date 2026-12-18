#!/usr/bin/env bash
# Regression tests for bin/public-hygiene-check.py and scripts/hooks/pre-push.sh.
set -uo pipefail
cd "$(dirname "$0")" || exit 1
REPO="$PWD"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/public-hygiene-test.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT

export HOME="$TMP/home"
mkdir -p "$HOME/.config"
unset PUBLIC_REPO_DENYLIST

CHECK="$REPO/bin/public-hygiene-check.py"
PASS=0
FAIL=0

ok() {
  if eval "$2"; then
    PASS=$((PASS + 1))
    echo "  ok  $1"
  else
    FAIL=$((FAIL + 1))
    echo "  NO  $1"
  fi
}

init_repo() {
  local dir="$1"
  mkdir -p "$dir"
  git -C "$dir" init -q -b main
  git -C "$dir" config user.name "houyen"
  git -C "$dir" config user.email "houyen@users.noreply.github.com"
}

echo "── 1. Clean repo & placeholder allowlist ──"
R1="$TMP/clean"
init_repo "$R1"
mkdir -p "$R1/docs" "$R1/bin" "$R1/scripts/hooks"
cp "$CHECK" "$R1/bin/public-hygiene-check.py"
cp "$REPO/scripts/hooks/pre-push.sh" "$R1/scripts/hooks/pre-push.sh"
cp "$REPO/test-public-hygiene.sh" "$R1/test-public-hygiene.sh"
chmod +x "$R1/bin/public-hygiene-check.py" "$R1/scripts/hooks/pre-push.sh"
cat > "$R1/docs/guide.md" <<'EOF'
Path placeholders: /Users/<name>, /home/<name>, C:\Users\<name>, /Users/example/code.
CI path: /home/runner/work/my-repo/my-repo
Emails: test@example.invalid, dev@example.com, partner@sms.example, 34957287+houyen@users.noreply.github.com.
Noreply: noreply@github.com, noreply@anthropic.com, noreply@openai.com, noreply@google.com.
SSH URLs: git@github.com:org/repo.git, deploy@prod-host.com:apps/svc, ssh://git@github.com/org/repo.git
Retina assets: logo@2x.png, hero@3x.webp, icon@1.5x.svg
URL auth fixture: https://u:pw@h.io
EOF
printf 'FOO=bar\n' > "$R1/.env.example"
printf 'FOO=bar\n' > "$R1/.env.sample"
printf 'FOO=bar\n' > "$R1/.env.template"
printf 'ssh-ed25519 AAAA test@example.invalid\n' > "$R1/id_ed25519.pub"
git -C "$R1" add bin/public-hygiene-check.py scripts/hooks/pre-push.sh test-public-hygiene.sh docs/guide.md .env.example .env.sample .env.template id_ed25519.pub

ok "staged clean + placeholders + SSH/retina/CI allowlist passes" 'python3 "$CHECK" --mode staged --repo "$R1" >/dev/null 2>&1'
git -C "$R1" commit -qm "init clean"
ok "tracked clean + placeholders + allowlist passes" 'python3 "$CHECK" --mode tracked --repo "$R1" >/dev/null 2>&1'
ok "push clean passes" 'python3 "$CHECK" --mode push --repo "$R1" >/dev/null 2>&1'
ok "pre-push.sh clean passes" '(cd "$R1" && bash scripts/hooks/pre-push.sh origin file:///dev/null </dev/null >/dev/null 2>&1)'

echo "── 2. Username paths (/Users, /home, Windows incl. lowercase/slash) & UTF-16 ──"
R2="$TMP/paths"
init_repo "$R2"
python3 - "$R2" <<'PY'
import sys
from pathlib import Path

r = Path(sys.argv[1])
(r / "mac.txt").write_text("cfg = /" + "Users/jdoe/work\n", encoding="utf-8")
(r / "linux.txt").write_text("cfg = /" + "home/jdoe/work\n", encoding="utf-8")
(r / "win.txt").write_text("cfg = C:\\" + "Users\\jdoe\\work\n", encoding="utf-8")
(r / "win_lower_bs.txt").write_text("cfg = c:\\" + "users\\jdoe\\work\n", encoding="utf-8")
(r / "win_lower_fs.txt").write_text("cfg = c:/" + "users/jdoe/work\n", encoding="utf-8")
(r / "utf16_le.txt").write_bytes(("cfg = /" + "Users/jdoe/utf16\n").encode("utf-16-le").replace(b"", b"\xff\xfe", 1))
(r / "utf16_be.txt").write_bytes(b"\xfe\xff" + ("mail = jdoe" + "@" + "acme-corp.com\n").encode("utf-16-be"))
(r / "utf16_clean.txt").write_bytes(("placeholder = /" + "Users/example/ok\n").encode("utf-16"))
PY
for f in mac.txt linux.txt win.txt win_lower_bs.txt win_lower_fs.txt utf16_le.txt; do
  git -C "$R2" reset -q
  git -C "$R2" add "$f"
  out="$(python3 "$CHECK" --mode staged --repo "$R2" 2>&1)"; rc=$?
  ok "staged blocks $f" '[ "$rc" -ne 0 ] && [[ "$out" == *"hardcoded"* ]]'
done
git -C "$R2" reset -q
git -C "$R2" add utf16_be.txt
out_u16be="$(python3 "$CHECK" --mode staged --repo "$R2" 2>&1)"; rc_u16be=$?
ok "staged blocks email in UTF-16 BE file" '[ "$rc_u16be" -ne 0 ] && [[ "$out_u16be" == *"non-placeholder email"* ]]'

git -C "$R2" reset -q
git -C "$R2" add utf16_clean.txt
ok "staged allows clean UTF-16 file" 'python3 "$CHECK" --mode staged --repo "$R2" >/dev/null 2>&1'

git -C "$R2" add mac.txt linux.txt win.txt win_lower_bs.txt win_lower_fs.txt utf16_le.txt utf16_be.txt
git -C "$R2" commit -qm "bad paths"
out_tr="$(python3 "$CHECK" --mode tracked --repo "$R2" 2>&1)"; rc_tr=$?
ok "tracked blocks all path variants and UTF-16 leaks" \
  '[ "$rc_tr" -ne 0 ] && [[ "$out_tr" == *"mac.txt"* && "$out_tr" == *"win_lower_bs.txt"* && "$out_tr" == *"win_lower_fs.txt"* && "$out_tr" == *"utf16_le.txt"* && "$out_tr" == *"utf16_be.txt"* ]]'

echo "── 3. Real email detection vs noreply allowlist ──"
R3="$TMP/emails"
init_repo "$R3"
python3 - "$R3" <<'PY'
import sys
from pathlib import Path

r = Path(sys.argv[1])
(r / "contact.md").write_text("Contact: " + "jdoe" + "@" + "acme-corp.com\n", encoding="utf-8")
(r / "anth.md").write_text("Contact: " + "alice" + "@" + "anthropic.com\n", encoding="utf-8")
PY
git -C "$R3" add contact.md
out_em="$(python3 "$CHECK" --mode staged --repo "$R3" 2>&1)"; rc_em=$?
ok "staged blocks real email" '[ "$rc_em" -ne 0 ] && [[ "$out_em" == *"non-placeholder email"* ]]'
git -C "$R3" commit -qm "bad email"
ok "tracked blocks real email" '! python3 "$CHECK" --mode tracked --repo "$R3" >/dev/null 2>&1'

git -C "$R3" rm -q contact.md
git -C "$R3" add anth.md
out_anth="$(python3 "$CHECK" --mode staged --repo "$R3" 2>&1)"; rc_anth=$?
ok "staged still blocks non-noreply @anthropic.com email" '[ "$rc_anth" -ne 0 ] && [[ "$out_anth" == *"anthropic.com"* ]]'

echo "── 4. Forbidden local config/key files ──"
R4="$TMP/files"
init_repo "$R4"
for fname in agy-profiles.conf agents.json service.json .env .env.local dev.pem priv.key state.sqlite3 .DS_Store id_ed25519; do
  printf 'x\n' > "$R4/$fname"
  git -C "$R4" reset -q
  git -C "$R4" add -f "$fname"
  out_fn="$(python3 "$CHECK" --mode staged --repo "$R4" 2>&1)"; rc_fn=$?
  ok "staged blocks forbidden file $fname" '[ "$rc_fn" -ne 0 ] && [[ "$out_fn" == *"forbidden"* ]]'
done
git -C "$R4" add -f agy-profiles.conf
git -C "$R4" commit -qm "bad file"
ok "tracked blocks forbidden file" '! python3 "$CHECK" --mode tracked --repo "$R4" >/dev/null 2>&1'

echo "── 5. Local denylist (~/.config/public-repo-denylist.txt & PUBLIC_REPO_DENYLIST) + full redaction ──"
R5="$TMP/denylist"
init_repo "$R5"
SECRET_WORD="TopSecretCorp99"
cat > "$HOME/.config/public-repo-denylist.txt" <<EOF
# Ignore comment line: CommentOnlyMarker

$SECRET_WORD
EOF
printf 'Note with CommentOnlyMarker should pass.\n' > "$R5/ok.md"
git -C "$R5" add ok.md
ok "denylist ignores # comments and blank lines" 'python3 "$CHECK" --mode staged --repo "$R5" >/dev/null 2>&1'
git -C "$R5" commit -qm "clean doc"

printf 'Internal project %s notes\n' "topsecretcorp99" > "$R5/leak.md"
git -C "$R5" add leak.md
out_dl="$(python3 "$CHECK" --mode staged --repo "$R5" 2>&1)"; rc_dl=$?
ok "default denylist blocks match (case-insensitive) without printing secret term" \
  '[ "$rc_dl" -ne 0 ] && [[ "$out_dl" == *"denylist entry"* ]] && [ "$(printf "%s" "$out_dl" | grep -ic "$SECRET_WORD")" -eq 0 ]'

# Clean up default denylist fixture immediately so later sections scan cleanly
rm -f "$HOME/.config/public-repo-denylist.txt"

CUSTOM_DL="$TMP/custom-denylist.txt"
DL_TERM="InternalCodeX77"
printf '%s\n' "$DL_TERM" > "$CUSTOM_DL"
git -C "$R5" reset -q
rm -f "$R5/leak.md"
python3 - "$R5" "$DL_TERM" <<'PY'
import sys
from pathlib import Path

r = Path(sys.argv[1])
term = sys.argv[2]
(r / f"{term}-notes.md").write_text(
    f"See {term} spec.\n"
    f"Path: /" + f"Users/{term}/dev\n"
    f"Win: c:\\" + f"users\\{term.lower()}\\dev\n"
    f"Mail: dev" + f"@{term.lower()}.com\n",
    encoding="utf-8",
)
(r / term).mkdir(exist_ok=True)
(r / term / "agents.json").write_text("{}\n", encoding="utf-8")
PY
git -C "$R5" add -f "${DL_TERM}-notes.md" "${DL_TERM}/agents.json"
out_cdl_all="$(PUBLIC_REPO_DENYLIST="$CUSTOM_DL" python3 "$CHECK" --mode staged --repo "$R5" 2>&1)"; rc_cdl_all=$?
ok "PUBLIC_REPO_DENYLIST redacts term in path, forbidden path, home path, win path, and email domain" \
  '[ "$rc_cdl_all" -ne 0 ] && [[ "$out_cdl_all" == *"<redacted-by-denylist>"* ]] && [ "$(printf "%s" "$out_cdl_all" | grep -ic "$DL_TERM")" -eq 0 ]'

out_cdl_json="$(PUBLIC_REPO_DENYLIST="$CUSTOM_DL" python3 "$CHECK" --mode staged --json --repo "$R5" 2>&1)"; rc_cdl_json=$?
ok "PUBLIC_REPO_DENYLIST redacts term in --json output" \
  '[ "$rc_cdl_json" -ne 0 ] && [ "$(printf "%s" "$out_cdl_json" | grep -ic "$DL_TERM")" -eq 0 ]'

git -C "$R5" commit -qm "denylist commit"
DL_LOWER="$(printf '%s' "$DL_TERM" | tr '[:upper:]' '[:lower:]')"
out_cdl_push="$(PUBLIC_REPO_DENYLIST="$CUSTOM_DL" GIT_AUTHOR_EMAIL="alice@${DL_LOWER}.com" python3 "$CHECK" --mode push --repo "$R5" 2>&1)"; rc_cdl_push=$?
ok "push mode redacts denylist term everywhere" \
  '[ "$rc_cdl_push" -ne 0 ] && [ "$(printf "%s" "$out_cdl_push" | grep -ic "$DL_TERM")" -eq 0 ]'

echo "── 6. Push mode (commit emails, Co-Authored-By, history vs working tree, unknown remote SHA, gitleaks) ──"
BARE="$TMP/remote.git"
git init --bare -q "$BARE"
R6="$TMP/push-repo"
init_repo "$R6"
git -C "$R6" remote add origin "$BARE"
mkdir -p "$R6/bin" "$R6/scripts/hooks"
cp "$CHECK" "$R6/bin/public-hygiene-check.py"
cp "$REPO/scripts/hooks/pre-push.sh" "$R6/scripts/hooks/pre-push.sh"
chmod +x "$R6/bin/public-hygiene-check.py" "$R6/scripts/hooks/pre-push.sh"
printf 'ok\n' > "$R6/README.md"
git -C "$R6" add README.md bin/public-hygiene-check.py scripts/hooks/pre-push.sh
git -C "$R6" commit -qm "seed"
git -C "$R6" push -q -u origin main

cat > "$R6/.git/hooks/pre-push" <<'HOOK'
#!/usr/bin/env bash
repo_root="$(git rev-parse --show-toplevel)"
exec "$repo_root/scripts/hooks/pre-push.sh" "$@"
HOOK
chmod +x "$R6/.git/hooks/pre-push"

BAD_EMAIL="alice"
BAD_EMAIL="${BAD_EMAIL}@company-internal.com"

# Bad author email commit
printf 'v2\n' >> "$R6/README.md"
git -C "$R6" add README.md
GIT_AUTHOR_EMAIL="$BAD_EMAIL" GIT_COMMITTER_EMAIL="houyen@users.noreply.github.com" \
  git -C "$R6" commit -qm "bad author commit"
out_pa="$(git -C "$R6" -c core.hooksPath="$R6/.git/hooks" push origin main 2>&1)"; rc_pa=$?
ok "git push blocked on non-noreply author email" '[ "$rc_pa" -ne 0 ] && [[ "$out_pa" == *"author email is not noreply/placeholder"* ]]'

# Reset and test bad committer email
git -C "$R6" reset --hard -q origin/main
printf 'v3\n' >> "$R6/README.md"
git -C "$R6" add README.md
GIT_AUTHOR_EMAIL="houyen@users.noreply.github.com" GIT_COMMITTER_EMAIL="$BAD_EMAIL" \
  git -C "$R6" commit -qm "bad committer commit"
out_pc="$(git -C "$R6" -c core.hooksPath="$R6/.git/hooks" push origin main 2>&1)"; rc_pc=$?
ok "git push blocked on non-noreply committer email" '[ "$rc_pc" -ne 0 ] && [[ "$out_pc" == *"committer email is not noreply/placeholder"* ]]'

# E5: Committed leak masked by uncommitted working-tree fix MUST still fail push
git -C "$R6" reset --hard -q origin/main
python3 - "$R6" <<'PY'
import sys
from pathlib import Path
Path(sys.argv[1], "README.md").write_text("leaked = /" + "Users/someone/work\n", encoding="utf-8")
PY
git -C "$R6" add README.md
git -C "$R6" commit -qm "commit leak"
printf 'clean in working tree only\n' > "$R6/README.md"
out_e5="$(git -C "$R6" -c core.hooksPath="$R6/.git/hooks" push origin main 2>&1)"; rc_e5=$?
ok "push blocks committed leak even when working tree is fixed" '[ "$rc_e5" -ne 0 ] && [[ "$out_e5" == *"hardcoded home path"* ]]'
git -C "$R6" checkout -- README.md

# E6: Leak added in one commit and deleted in the next commit within push range MUST still fail push
git -C "$R6" reset --hard -q origin/main
python3 - "$R6" <<'PY'
import sys
from pathlib import Path
r = Path(sys.argv[1])
(r / "tmp.txt").write_text("path = /" + "Users/someone/tmp\nmail = carol" + "@realcorp.com\n", encoding="utf-8")
(r / "agents.json").write_text("{}\n", encoding="utf-8")
PY
git -C "$R6" add -f tmp.txt agents.json
git -C "$R6" commit -qm "add leak temporarily"
git -C "$R6" rm -q tmp.txt agents.json
git -C "$R6" commit -qm "delete leak before push"
out_e6="$(git -C "$R6" -c core.hooksPath="$R6/.git/hooks" push origin main 2>&1)"; rc_e6=$?
ok "push blocks file added then deleted within same push range" '[ "$rc_e6" -ne 0 ] && [[ "$out_e6" == *"tmp.txt"* ]] && [[ "$out_e6" == *"agents.json"* ]]'

# E7: Unknown remote SHA on stdin MUST NOT fail open
git -C "$R6" reset --hard -q origin/main
printf 'v_unknown_remote\n' >> "$R6/README.md"
git -C "$R6" add README.md
GIT_AUTHOR_EMAIL="$BAD_EMAIL" GIT_COMMITTER_EMAIL="houyen@users.noreply.github.com" \
  git -C "$R6" commit -qm "unpushed bad email"
local_sha_e7="$(git -C "$R6" rev-parse HEAD)"
out_e7="$(printf 'refs/heads/main %s refs/heads/main deadbeefdeadbeefdeadbeefdeadbeefdeadbeef\n' "$local_sha_e7" | python3 "$CHECK" --mode push --repo "$R6" 2>&1)"; rc_e7=$?
ok "push mode with unknown remote sha does not fail open" '[ "$rc_e7" -ne 0 ] && [[ "$out_e7" == *"author email is not noreply/placeholder"* ]]'

# Uncommitted working tree leak must NOT trigger push mode when committed tip is clean
git -C "$R6" reset --hard -q origin/main
printf 'uncommitted /%s/someone/draft\n' 'Users' > "$R6/README.md"
ok "push mode ignores uncommitted working tree when committed tip & range are clean" \
  'python3 "$CHECK" --mode push --repo "$R6" >/dev/null 2>&1'
git -C "$R6" checkout -- README.md

# Co-Authored-By standard noreply trailers + noreply@github.com committer MUST pass push
git -C "$R6" reset --hard -q origin/main
printf 'v4\n' >> "$R6/README.md"
git -C "$R6" add README.md
GIT_COMMITTER_EMAIL="noreply@github.com" git -C "$R6" commit -qm "$(cat <<'MSG'
good commit with trailers

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Co-Authored-By: Gemini <noreply@google.com>
Co-Authored-By: GPT-6 <noreply@openai.com>
Co-Authored-By: GitHub <noreply@github.com>
Co-Authored-By: Dev <34957287+houyen@users.noreply.github.com>
MSG
)"
ok "git push succeeds with Co-Authored-By noreply trailers & noreply@github.com committer" \
  'git -C "$R6" -c core.hooksPath="$R6/.git/hooks" push -q origin main'

# Co-Authored-By with a real non-noreply email MUST still fail push
printf 'v5\n' >> "$R6/README.md"
git -C "$R6" add README.md
git -C "$R6" commit -qm "$(printf 'bad trailer\n\nCo-Authored-By: Bob <%s>\n' "$BAD_EMAIL")"
out_bt="$(git -C "$R6" -c core.hooksPath="$R6/.git/hooks" push origin main 2>&1)"; rc_bt=$?
ok "git push blocked on Co-Authored-By with real email" '[ "$rc_bt" -ne 0 ] && [[ "$out_bt" == *"non-placeholder email"* ]]'
git -C "$R6" reset --hard -q origin/main

# Gitleaks optional PATH fallback: push mode still works cleanly when gitleaks is absent
PATH="/usr/bin:/bin" python3 "$CHECK" --mode push --repo "$R6" >/dev/null 2>&1
ok "push mode works cleanly when gitleaks is not on PATH" '[ $? -eq 0 ]'

# If gitleaks is available, verify push mode blocks leaked token
if command -v gitleaks >/dev/null 2>&1; then
  R7="$TMP/leak-repo"
  init_repo "$R7"
  python3 - "$R7" <<'PY'
import sys
from pathlib import Path

Path(sys.argv[1], "cfg.py").write_text('TOKEN = "ghp_' + 'A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"\n', encoding="utf-8")
PY
  git -C "$R7" add cfg.py
  git -C "$R7" commit -qm "add fake token"
  out_gl="$(python3 "$CHECK" --mode push --repo "$R7" 2>&1)"; rc_gl=$?
  ok "push mode runs gitleaks and blocks leaked token" '[ "$rc_gl" -ne 0 ] && [[ "$out_gl" == *"gitleaks:"* ]]'
fi

echo "── 7. Real repository checks ──"
ok "my-agent-harness passes --mode tracked" 'python3 "$CHECK" --mode tracked --repo "$REPO" >/dev/null 2>&1'
HEAD_INFO="$(git -C "$REPO" log -1 --format='%ae|%s' HEAD 2>/dev/null || true)"
if [[ "$HEAD_INFO" == agent-handoff@localhost\|agent-handoff:\ diff\ base\ snapshot* ]]; then
  ok "my-agent-harness --mode push clean apart from agent-handoff snapshot commit" \
    'python3 - "$CHECK" "$REPO" <<'\''PY'\''
import json, subprocess, sys
res = subprocess.run([sys.executable, sys.argv[1], "--mode", "push", "--json", "--repo", sys.argv[2]], capture_output=True, text=True)
data = json.loads(res.stdout)
head = subprocess.check_output(["git", "-C", sys.argv[2], "rev-parse", "--short=8", "HEAD"], text=True).strip()
allowed = {
    f"commit {head}: author email is not noreply/placeholder (agent-handoff@localhost)",
    f"commit {head}: committer email is not noreply/placeholder (agent-handoff@localhost)",
}
unexpected = [v for v in data["violations"] if v not in allowed]
assert not unexpected, f"unexpected violations: {unexpected}"
PY'
else
  ok "my-agent-harness passes --mode push" 'python3 "$CHECK" --mode push --repo "$REPO" >/dev/null 2>&1'
fi

echo
echo "TỔNG: $((PASS + FAIL)) test · $PASS PASS · $FAIL FAIL"
[ "$FAIL" -eq 0 ]
