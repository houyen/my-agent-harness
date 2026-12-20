#!/usr/bin/env bash
# test-broad.sh — bộ test lõi sau khi rút gọn còn 6 rule (R4/R8/R19/R20/R21/R22):
# R20 canonical (path/files/claude-hook), robustness fail-open (hook) / fail-closed (files, CI), R22 browser-guard.
# require_origin biên, files-mode, claude-hook hỏng, và KNOWN GAPS (chứng minh vì sao cần CI).
set -uo pipefail
cd "$(dirname "$0")"
CLI="bin/llmwiki-validate.py"
T=0; P=0; F=0
assert(){ local want="$1" desc="$2" got="$3"; T=$((T+1))
  if [ "$got" = "$want" ]; then P=$((P+1)); printf '  \033[1;32mok\033[0m  %s\n' "$desc"
  else F=$((F+1)); printf '  \033[1;31mNO\033[0m  %s \033[2m(want %s got %s)\033[0m\n' "$desc" "$want" "$got"; fi; }
pm(){ python3 "$CLI" path "$1" >/dev/null 2>&1; }                 # path mode
fl(){ local d="$1"; shift; ( cd "$d" && python3 "$OLDPWD/$CLI" --policy "$OLDPWD/policy.yaml" files "$@" ); }  # files mode, path tương đối
hk(){ printf '%s' "$1" | python3 "$CLI" claude-hook >/dev/null 2>&1; }  # claude-hook mode
# Hook ghi .claude/audit/ dưới CLAUDE_PROJECT_DIR → trỏ vào thư mục tạm, không bẩn repo đang test.
export CLAUDE_PROJECT_DIR="$(mktemp -d)"; trap 'rm -rf "$CLAUDE_PROJECT_DIR"' EXIT

echo "── E. files mode (layer=repo) · R20 ──"
tmp="$(mktemp -d)"; mkdir -p "$tmp/self-docs/engine"
printf '%b' '---\nid: self-docs/engine/good\ncanonical_question: q\naliases: [a]\nentity_type: runbook\ndomain: d\nlast_verified: 2026-09-17\n---\n# g\n\nbody\n' > "$tmp/self-docs/engine/good.md"
printf '# bad no frontmatter\n' > "$tmp/self-docs/engine/bad.md"
printf '# notes\n' > "$tmp/notes.md"
fl "$tmp" "self-docs/engine/good.md" >/dev/null 2>&1;                          assert 0 "repo: self-doc tốt" $?
fl "$tmp" "self-docs/engine/bad.md" >/dev/null 2>&1;                           assert 1 "repo: self-doc thiếu frontmatter fail" $?
fl "$tmp" "self-docs/engine/good.md" self-docs/engine/bad.md >/dev/null 2>&1; assert 1 "repo: lô [tốt,xấu] → fail" $?
fl "$tmp" "notes.md" >/dev/null 2>&1;                                          assert 0 "repo: .md ngoài self-docs không bị soi" $?
fl "$tmp" "self-docs/engine/nope.md" >/dev/null 2>&1;                          assert 3 "repo: file không tồn tại → LỖI exit 3 (CI đã lọc file xoá)" $?
rm -rf "$tmp"

echo "── F. claude-hook robustness (fail-open / không áp dụng = 0) ──"
hk '{';                                                              assert 0 "JSON hỏng → fail-open" $?
printf '' | python3 "$CLI" claude-hook >/dev/null 2>&1;             assert 0 "stdin rỗng → fail-open" $?
hk '{"tool_name":"Read","tool_input":{"file_path":"self-docs/x.md"}}'; assert 0 "tool Read (không phải write) → 0" $?
hk '{"tool_name":"Write"}';                                         assert 0 "thiếu tool_input → 0" $?
hk '{"tool_name":"MultiEdit","tool_input":{"file_path":"self-docs/x.md","content":"# x"}}'; assert 2 "MultiEdit→self-docs thiếu frontmatter vẫn chặn" $?
hk '{"tool_name":"Write","tool_input":{"file_path":"src/app.ts","content":"x"}}'; assert 0 "file ngoài self-docs → 0" $?
hk '{"tool_name":"Write","tool_input":{"file_path":"llmwiki/raw/x.md","content":"x"}}'; assert 0 "raw/ không còn bị chặn (R1 đã bỏ)" $?

echo "── G. mode/policy robustness ──"
python3 "$CLI" frobnicate x >/dev/null 2>&1;                        assert 3 "mode lạ → exit 3 (hook Claude chỉ chặn ở exit 2)" $?
python3 "$CLI" --policy /no/such.yaml path self-docs/x.md >/dev/null 2>&1; assert 0 "policy thiếu → fail-open" $?
python3 "$CLI" path "" >/dev/null 2>&1;                             assert 0 "path rỗng → 0" $?
r=$(printf '%s' '{"tool_name":"Write","tool_input":{"file_path":"self-docs/x.md","content":"# x"}}' | python3 "$CLI" claude-hook 2>&1 >/dev/null)
case "$r" in *R20*) assert 0 "thiếu frontmatter báo đúng [R20]" 0;; *) assert 0 "thiếu frontmatter báo đúng [R20]" 1;; esac

# ── J. R20 self_docs_canonical ─────────────────────────────────────────
hk '{"tool_name":"Write","tool_input":{"file_path":"self-docs/runbook.md","content":"# Runbook\n\nNo frontmatter"}}'; assert 2 "R20: self-docs thiếu frontmatter bị chặn" $?
hk '{"tool_name":"Write","tool_input":{"file_path":"self-docs/engine/calc.md","content":"---\nid: self-docs/engine/calc\naliases: [calc]\n---\n# Calc"}}'; assert 2 "R20: self-docs thiếu canonical fields bị chặn" $?
hk '{"tool_name":"Write","tool_input":{"file_path":"self-docs/engine/calc.md","content":"---\nid: self-docs/engine/calc\ncanonical_question: How to calculate\naliases: [calc]\nentity_type: invalid_type\ndomain: self-docs > engine\nlast_verified: 2026-09-17\n---\n# Calc"}}'; assert 2 "R20: self-docs entity_type lạ bị chặn" $?
hk '{"tool_name":"Write","tool_input":{"file_path":"self-docs/engine/calc.md","content":"---\nid: self-docs/engine/calc\ncanonical_question: How to calculate\naliases: [calc]\nentity_type: runbook\ndomain: self-docs > engine\nlast_verified: 2026-09-17\n---\n"}}'; assert 2 "R20: self-docs body rỗng bị chặn" $?
hk '{"tool_name":"Write","tool_input":{"file_path":"self-docs/engine/calc.md","content":"---\nid: self-docs/engine/calc\ncanonical_question: How to calculate salary\naliases: [calc salary, engine]\nentity_type: runbook\ndomain: self-docs > engine\nlast_verified: 2026-09-17\n---\n# Calc\n\nValid canonical content."}}'; assert 0 "R20: self-docs đủ chuẩn canonical qua" $?
hk '{"tool_name":"Write","tool_input":{"file_path":"self-docs/MEMORY_INDEX.md","content":"# Index\nNo frontmatter"}}'; assert 0 "R20: MEMORY_INDEX.md miễn trừ" $?

# ── J2. R20 với file_path TUYỆT ĐỐI (dạng Claude Code gửi thật) ──
PD="$CLAUDE_PROJECT_DIR"
hk "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$PD/self-docs/x.md\",\"content\":\"# x\"}}"; assert 2 "R20: đường dẫn tuyệt đối trong dự án vẫn bị chặn" $?
hk "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$PD/src/self-docs/x.md\",\"content\":\"# x\"}}"; assert 0 "R20: self-docs/ lồng sâu không khớp glob gốc" $?
hk '{"tool_name":"Write","tool_input":{"file_path":"/elsewhere/self-docs/x.md","content":"# x"}}'; assert 0 "R20: file ngoài gốc dự án không bị soi" $?
python3 "$CLI" path "$PD/self-docs/x.md" >/dev/null 2>&1;                    assert 0 "R20 path mode: file chưa tồn tại → bỏ qua" $?

# ── K. R22 orca_browser_only (harness-events.py browser-guard, block=2) ──
EV="bin/harness-events.py"
# ── K0. R19 knowledgelib-nudge là TUỲ CHỌN: im lặng khi chưa cài, nhắc khi bật ──
kt=$(mktemp -d); HOME_KL="$kt/home"; mkdir -p "$HOME_KL"
kl(){ ( cd "$kt" && HOME="$HOME_KL" HARNESS_KNOWLEDGELIB="$1" LLMWIKI_KNOWLEDGELIB_GATE_EVERY=1 CLAUDE_PROJECT_DIR="$kt" python3 "$OLDPWD/$EV" knowledgelib </dev/null 2>&1 ); }
assert 0 "R19: chưa cài KnowledgeLib → không in nhắc" "$(kl off | grep -c 'knowledgelib-nudge')"
assert 0 "R19: không cờ, không ~/.claude.json, không KNOWLEDGELIB_HOME → không in nhắc" "$(kl '' | grep -c 'knowledgelib-nudge')"
assert 1 "R19: HARNESS_KNOWLEDGELIB=on → có nhắc" "$(kl on | grep -c 'knowledgelib-nudge')"
rm -rf "$kt"

bg(){ printf '%s' "$1" | python3 "$EV" browser-guard >/dev/null 2>&1; }
bg '{"tool_name":"Bash","tool_input":{"command":"open https://example.com"}}';                     assert 2 "R22: open <url> bị chặn" $?
bg '{"tool_name":"Bash","tool_input":{"command":"open -a \"Google Chrome\" https://x.io"}}';       assert 2 "R22: open -a Chrome bị chặn" $?
bg '{"tool_name":"Bash","tool_input":{"command":"bash -c \"open https://x.io\""}}';                   assert 2 "R22: bash -c <script mở URL> bị chặn" $?
bg '{"tool_name":"Bash","tool_input":{"command":"bash -c \"echo hi\""}}';                            assert 0 "R22: bash -c lệnh thường không bị chặn" $?
bg '{"tool_name":"Bash","tool_input":{"command":"open -a Safari"}}';                              assert 2 "R22: open -a Safari bị chặn" $?
bg '{"tool_name":"Bash","tool_input":{"command":"open report.html"}}';                            assert 2 "R22: open file.html bị chặn" $?
bg '{"tool_name":"Bash","tool_input":{"command":"xdg-open http://localhost:3000"}}';              assert 2 "R22: xdg-open bị chặn" $?
bg '{"tool_name":"Bash","tool_input":{"command":"python3 -m webbrowser http://x.io"}}';           assert 2 "R22: python -m webbrowser bị chặn" $?
bg '{"tool_name":"Bash","tool_input":{"command":"cd app && npm run dev && open http://localhost:3000"}}'; assert 2 "R22: open sau && bị chặn" $?
bg '{"tool_name":"Bash","tool_input":{"command":"sudo -u me open https://x.io"}}';                assert 0 "R22: wrapper lạ (-u) không đoán, fail-open" $?
bg '{"tool_name":"Bash","tool_input":{"command":"orca tab create --url https://example.com --json"}}'; assert 0 "R22: orca tab create qua" $?
bg '{"tool_name":"Bash","tool_input":{"command":"moli fetch https://example.com --dump markdown --wait domstable"}}'; assert 0 "R22: moli fetch qua" $?
bg '{"tool_name":"Bash","tool_input":{"command":"moli serve --cdp-port 9222 --layout"}}';         assert 0 "R22: moli serve CDP qua" $?
bg '{"tool_name":"Bash","tool_input":{"command":"open ."}}';                                      assert 0 "R22: open thư mục (Finder) qua" $?
bg '{"tool_name":"Bash","tool_input":{"command":"open report.pdf"}}';                             assert 0 "R22: open file pdf qua" $?
bg '{"tool_name":"Bash","tool_input":{"command":"git commit -m \"fix: open https://x.io in orca\""}}'; assert 0 "R22: chuỗi trong commit message không chặn nhầm" $?
bg '{"tool_name":"Bash","tool_input":{"command":"grep xdg-open README.md"}}';                     assert 0 "R22: grep xdg-open (đối số) qua" $?
bg '{"tool_name":"Write","tool_input":{"file_path":"a.md","content":"open https://x.io"}}';        assert 0 "R22: tool không phải Bash qua" $?
bg 'not json';                                                                                     assert 0 "R22: stdin hỏng fail-open" $?
HARNESS_ALLOW_SYSTEM_BROWSER=1 bg '{"tool_name":"Bash","tool_input":{"command":"open https://example.com"}}'; assert 0 "R22: env mở khoá tạm" $?

# ── L. decisions.jsonl (bằng chứng mỗi lần chặn) + R4 ghi Bash đã che secret ──
AD="$CLAUDE_PROJECT_DIR/.claude/audit"; rm -rf "$AD"
bg '{"tool_name":"Bash","tool_input":{"command":"cd x && open https://example.com"}}'
hk '{"tool_name":"Write","tool_input":{"file_path":"self-docs/x.md","content":"# x"}}'
n=$(wc -l < "$AD/decisions.jsonl" 2>/dev/null | tr -d ' ');            assert 2 "decisions: 2 lần chặn → 2 dòng" "${n:-0}"
r=$(python3 -c 'import json,sys; d=[json.loads(l) for l in open(sys.argv[1])]; print(d[0]["rule"], d[0]["match"], d[1]["rule"], d[1]["subject"], all(x["input_sha"] and x["policy_sha"] and x["engine_sha"] for x in d))' "$AD/decisions.jsonl")
assert "R22 open https://example.com R20 self-docs/x.md True" "decisions: rule + đoạn khớp + hash đủ" "$r"
bg '{"tool_name":"Bash","tool_input":{"command":"orca tab create --url https://x.io"}}'
hk '{"tool_name":"Write","tool_input":{"file_path":"src/a.ts","content":"x"}}'
n=$(wc -l < "$AD/decisions.jsonl" | tr -d ' ');                        assert 2 "decisions: lệnh được qua không ghi" "$n"
# redact: giá trị chứa dấu cách phải che trọn, dù argv nối bằng shlex.join hay chuỗi shell
python3 -B - "$(dirname "$CLI")" >"$AD/redact.out" 2>&1 <<'PY'
import shlex, sys
sys.path.insert(0, sys.argv[1])
import harness_audit as A
argv = [
    ["env", "MY_TOKEN=fakeone faketwo fakethree", "open", "https://x.io"],
    ["env", "MY_TOKEN=it's fakeone faketwo", "open", "https://x.io"],
    ["open", "--token=fakeone faketwo", "https://x.io"],
    ["open", "--password", "it's fakeone faketwo", "https://x.io"],
    ["bash", "-lc", "API_KEY='fakeone faketwo' open https://x.io"],
    ["bash", "-lc", 'API_KEY="fakeone faketwo" open https://x.io'],
    ["docker", "run", "--env=MY_TOKEN=fakeone faketwo", "https://x.io"],
    ["curl", "https://x.io", "-d", "a=1&token=1&API_KEY=fakeone faketwo"],
    ["sshpass", "-p", "fakeone faketwo", "open", "https://x.io"],
    ["sshpass", "-pfakeone faketwo", "open", "https://x.io"],
    ["mysql", "-u", "root", "-pfakeone faketwo", "https://x.io"],
]
text = [
    "env 'MY_TOKEN=fakeone faketwo' open https://x.io",
    'env "MY_TOKEN=fakeone \\"faketwo" open https://x.io',
    "MY_TOKEN=fakeone\\ faketwo open https://x.io",
    "MY_TOKEN='fakeone '\"faketwo\" open https://x.io",
    "docker run --env='MY_TOKEN=fakeone faketwo' https://x.io",
    "MY_TOKEN=***fakeone open https://x.io",
    "mysql -p'fakeone faketwo' https://x.io",
]
out = [A.redact(c) for c in [shlex.join(a) for a in argv] + text]
bad = [o for o in out if "fake" in o or "https://x.io" not in o]
print("ok" if not bad else "LỘ/MẤT: " + " | ".join(bad))
PY
r=$(cat "$AD/redact.out");                                                                   assert ok "redact: secret chứa dấu cách che trọn, phần còn lại giữ nguyên" "$r"
python3 -B - "$(dirname "$CLI")" >"$AD/redact.out" 2>&1 <<'PY'
import sys, time
sys.path.insert(0, sys.argv[1])
import harness_audit as A
keep = ["git commit -m 'fix token = parser'", "bash -lc 'open https://x.io'", "echo 'a b' \"c d\""]
same = A.redact(keep[1]) == keep[1] and A.redact(keep[2]) == keep[2]
t = time.monotonic()
for s in ("TOKEN=" + "'\"" * 20000, "'TOKEN=" + "a " * 20000, "'" * 40000, "mysql " + "'-p" * 5000):
    A.redact(s)
print("ok" if same and time.monotonic() - t < 5 else "đổi lệnh thường hoặc quá chậm")
PY
r=$(cat "$AD/redact.out");                                                                   assert ok "redact: lệnh thường không đổi, chuỗi nháy lệch không treo" "$r"
HARNESS_NO_DECISIONS=1 bg '{"tool_name":"Bash","tool_input":{"command":"open https://x.io"}}'; assert 2 "HARNESS_NO_DECISIONS vẫn chặn" $?
n=$(wc -l < "$AD/decisions.jsonl" | tr -d ' ');                        assert 2 "HARNESS_NO_DECISIONS=1 không ghi" "$n"
printf '%s' '{"tool_name":"Bash","tool_input":{"command":"GITHUB_TOKEN=ghp_aaaaaaaaaaaaaaaaaaaaaaaa gh api x --token=zz && curl https://u:pw@h.io -H \"Authorization: Bearer abcdefghij\" && mkdir -p a/b"}}' | python3 "$EV" audit
c=$(tail -1 "$AD/audit.jsonl")
case "$c" in *ghp_a*|*:pw@*|*abcdefghij*|*=zz*) assert 0 "R4: secret trong lệnh Bash bị che" 1;; *) assert 0 "R4: secret trong lệnh Bash bị che" 0;; esac
case "$c" in *"mkdir -p a/b"*) assert 0 "R4: phần không nhạy cảm giữ nguyên" 0;; *) assert 0 "R4: phần không nhạy cảm giữ nguyên" 1;; esac
HARNESS_AUDIT_NO_BASH=1 sh -c "printf '%s' '{\"tool_name\":\"Bash\",\"tool_input\":{\"command\":\"ls\"}}' | python3 $EV audit"
n=$(grep -c '"cmd": "ls"' "$AD/audit.jsonl");                          assert 0 "HARNESS_AUDIT_NO_BASH=1 không ghi lệnh" "$n"
grep -q "## Bị chặn (2 lần" "$AD/log.md" && g=1 || g=0;                 assert 1 "log.md có mục Bị chặn" $g

echo "── S. files mode nghiêm (sàn CI/pre-commit) · hook vẫn fail-open ──"
st="$(mktemp -d)"; mkdir -p "$st/self-docs"; printf '# x\n' > "$st/self-docs/x.md"
fl "$st" self-docs/x.md >/dev/null 2>&1;                                        assert 1 "files: vi phạm thật → exit 1" $?
( cd "$st" && python3 "$OLDPWD/$CLI" --policy /no/such.yaml files self-docs/x.md ) >/dev/null 2>&1; assert 3 "files: policy thiếu → exit 3" $?
printf 'rules: [\n' > "$st/bad.yaml"
( cd "$st" && python3 "$OLDPWD/$CLI" --policy "$st/bad.yaml" files self-docs/x.md ) >/dev/null 2>&1; assert 3 "files: policy YAML hỏng → exit 3" $?
printf -- '- a\n- b\n' > "$st/list.yaml"
( cd "$st" && python3 "$OLDPWD/$CLI" --policy "$st/list.yaml" files self-docs/x.md ) >/dev/null 2>&1; assert 3 "files: policy không phải mapping → exit 3" $?
python3 "$CLI" --policy "$st/bad.yaml" path self-docs/x.md >/dev/null 2>&1;     assert 0 "path: policy YAML hỏng → vẫn fail-open" $?
mkdir -p "$st/noyaml"; printf 'raise ImportError("gia lap thieu pyyaml")\n' > "$st/noyaml/yaml.py"
( cd "$st" && PYTHONPATH="$st/noyaml" python3 "$OLDPWD/$CLI" --policy "$OLDPWD/policy.yaml" files self-docs/x.md ) >/dev/null 2>&1; assert 3 "files: thiếu pyyaml → exit 3" $?
printf '{' | PYTHONPATH="$st/noyaml" python3 "$CLI" claude-hook >/dev/null 2>&1;  assert 0 "claude-hook: thiếu pyyaml → vẫn fail-open" $?

echo "── T. bước CI sinh bởi gen-converters (chạy thật trong repo git tạm) ──"
g="$st/gen"; mkdir -p "$g"; cp policy.yaml gen-converters.py "$g/"; cp -R bin "$g/bin"; rm -rf "$g/bin/__pycache__"
( cd "$g" && python3 gen-converters.py >/dev/null 2>&1 )
python3 - "$g/out/ci/harness.yml" "$st/ci-step.sh" <<'PY'
import sys, yaml
steps = yaml.safe_load(open(sys.argv[1]))["jobs"]["validate"]["steps"]
run = [s["run"] for s in steps if "llmwiki-validate" in s.get("run", "")][0]
run = run.replace("${{ github.event.pull_request.base.sha || github.event.before }}", "$BASE")
open(sys.argv[2], "w").write(run)
PY
r="$st/repo"; mkdir -p "$r/harness/poc-vendor-neutral" "$r/self-docs"
cp -R bin "$r/harness/poc-vendor-neutral/bin"; cp policy.yaml "$r/harness/poc-vendor-neutral/"
gc(){ git -C "$r" -c user.name=t -c user.email=t@t "$@"; }
gc init -q; printf '# old\n' > "$r/gone.md"; printf 'x\n' > "$r/a.txt"; gc add -A; gc commit -qm base
B1=$(gc rev-parse HEAD)
gc rm -q gone.md; printf 'y\n' > "$r/a.txt"; gc add -A; gc commit -qm del
ci(){ ( cd "$r" && BASE="$1" bash "$st/ci-step.sh" ) 2>&1; }
out=$(ci "$B1");                                                                 assert 0 "CI: chỉ xoá .md → không đỏ oan (--diff-filter=d)" $?
assert 1 "CI: báo no changed .md" "$(grep -qF 'no changed .md' <<<"$out" && echo 1 || echo 0)"
B2=$(gc rev-parse HEAD); printf '# bad\n' > "$r/self-docs/bad.md"; gc add -A; gc commit -qm bad
ci "$B2" >/dev/null;                                                             assert 1 "CI: self-doc xấu → đỏ" $?
ci "0000000000000000000000000000000000000000" >/dev/null;                       assert 1 "CI: before=000…0 (nhánh mới) → kiểm commit HEAD, đỏ" $?
out=$(ci "deadbeefdeadbeefdeadbeefdeadbeefdeadbeef");                           assert 1 "CI: base không có trong lịch sử → đỏ, không xanh giả" $?
assert 1 "CI: in ::error rõ ràng" "$(grep -qF '::error::base' <<<"$out" && echo 1 || echo 0)"
rm -rf "$st"

echo
printf '\033[1mTỔNG: %d test · %d PASS · %d FAIL\033[0m\n' "$T" "$P" "$F"
[ "$F" = 0 ] || exit 1
