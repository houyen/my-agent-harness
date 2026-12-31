#!/usr/bin/env bash
# test-skills.sh — kiểm cấu trúc mọi skill trong skills/: name khớp thư mục, có description, có dòng NOTICE, SHA256SUMS khớp,
# cộng static validator (py_compile, script_ref, agent frontmatter, hook JSON schema) và fixture âm tính.
cd "$(dirname "$0")" || exit 1
T=0; F=0
ok(){ T=$((T+1)); printf '  \033[1;32mok\033[0m  %s\n' "$1"; }
bad(){ T=$((T+1)); F=$((F+1)); printf '  \033[1;31mFAIL\033[0m %s\n' "$1"; }
fm(){ awk 'NR==1&&$0!="---"{exit} NR>1&&$0=="---"{exit} NR>1{print}' "$1"; }
for d in skills/*/; do
  n=$(basename "$d"); f="$d/SKILL.md"
  [ -f "$f" ] || { bad "$n: thiếu SKILL.md"; continue; }
  name=$(fm "$f" | sed -n 's/^name:[[:space:]]*//p' | head -1 | tr -d '"'"'")
  [ "$name" = "$n" ] && ok "$n: name khớp thư mục" || bad "$n: name='$name' ≠ thư mục"
  fm "$f" | grep -q '^description:' && ok "$n: có description" || bad "$n: thiếu description"
  grep -q "\`$n\`" skills/NOTICE.md && ok "$n: có trong NOTICE.md" || bad "$n: thiếu trong NOTICE.md (nguồn/giấy phép)"
done
( cd skills && shasum -a 256 -c SHA256SUMS >/dev/null 2>&1 ) && ok "SHA256SUMS khớp" || bad "SHA256SUMS lệch (chạy lại lệnh sinh trong README)"

if vout=$(python3 bin/harness-validate.py 2>&1); then
  ok "$vout"
else
  bad "harness-validate: $vout"
fi

# Fixture âm tính cho bin/harness-validate.py (kiểm các lỗi bị bắt thật, không chỉ đi qua repo sạch).
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
python3 - "$TMP" <<'PY'
import json
import subprocess
import sys
from pathlib import Path

tmp = Path(sys.argv[1])
validator = Path("bin/harness-validate.py").resolve()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


# 1. Skill có script lỗi cú pháp + tham chiếu script không tồn tại + name lệch thư mục
write(
    tmp / "skills/bad-skill/SKILL.md",
    "---\nname: wrong-name\ndescription: \"test\"\n---\nRun `python3 ~/.claude/skills/bad-skill/scripts/missing.py`\n",
)
write(tmp / "skills/bad-skill/scripts/broken.py", "def oops(:\n    pass\n")
# 2. Agent sai tên
write(tmp / "agents/reviewer.md", "---\nname: other\ndescription: \"x\"\n---\nbody\n")
# 3. Hook JSON sai event PascalCase và sai type
bad_hooks = tmp / "bad-hooks.json"
write(
    bad_hooks,
    json.dumps(
        {
            "hooks": {
                "preToolUse": [{"hooks": [{"type": "command", "command": "echo hi"}]}],
                "PostToolUse": [{"hooks": [{"type": "prompt", "command": ""}]}],
            }
        }
    ),
)

res = subprocess.run(
    [
        sys.executable,
        str(validator),
        "--root",
        str(tmp),
        "--skip-bin",
        "--no-default-hooks",
        "--hooks-file",
        str(bad_hooks),
        "--json",
    ],
    capture_output=True,
    text=True,
)
assert res.returncode == 1, f"expected rc 1, got {res.returncode}"
data = json.loads(res.stdout)
checks = {e["check"] for e in data["errors"]}
expected = {"py-compile", "script-ref", "skill-frontmatter", "agent-frontmatter", "hooks-schema"}
missing = expected - checks
assert not missing, f"missing expected checks: {missing} (got {data['errors']})"

# 4. Tên event theo từng client: event có thật thì qua, sai client hoặc sai chính tả thì báo.
def hook_errors(rel, *events):
    f = tmp / rel
    write(f, json.dumps({"hooks": {e: [{"hooks": [{"type": "command", "command": "true"}]}] for e in events}}))
    r = subprocess.run([sys.executable, str(validator), "--root", str(tmp / "empty"), "--skip-bin", "--no-default-hooks",
                        "--hooks-file", str(f), "--json"], capture_output=True, text=True)
    return [e["detail"] for e in json.loads(r.stdout)["errors"] if e["check"] == "hooks-schema"]
(tmp / "empty").mkdir()
assert hook_errors("p/.claude/settings.json", "UserPromptExpansion", "PostToolUseFailure", "Notification") == []
assert hook_errors("p/.codex/hooks.json", "PreModelRequest", "Interrupt", "SessionEnd") == []
assert len(hook_errors("p/.codex/hooks.json", "UserPromptExpansion", "Notification")) == 2
assert len(hook_errors("p/.claude/settings.json", "PreModelRequest", "PostToolUseFailed")) == 2
assert hook_errors("p/other.json", "PreModelRequest", "UserPromptExpansion") == []
assert len(hook_errors("p/other.json", "PostToolUseFailed")) == 1
# Doctor giữ bản sao danh sách Codex (chạy độc lập, không import): hai bản phải khớp.
import importlib.util
def load(path):
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location(path.stem.replace("-", "_"), path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
assert load(validator).CODEX_HOOK_EVENTS == load(validator.parent / "harness-doctor.py").CODEX_HOOK_EVENTS

# 5. Frontmatter phải đọc được bằng parser YAML chặt và mô tả không quá 1.024 ký tự (chuẩn Agent Skills).
def skill_errors(name, frontmatter):
    case = tmp / f"fm-{name}"
    write(case / "skills" / name / "SKILL.md", f"---\nname: {name}\n{frontmatter}\n---\nbody\n")
    r = subprocess.run([sys.executable, str(validator), "--root", str(case), "--skip-bin", "--no-default-hooks", "--json"],
                       capture_output=True, text=True)
    return [e["check"] for e in json.loads(r.stdout)["errors"]]
assert skill_errors("colon", "description: Restyle without breaking behavior: find patterns") == ["skill-yaml"]
assert skill_errors("colon-end", "description: Use when asked to deploy:") == ["skill-yaml"]
assert skill_errors("colon-wrap", "description: Restyle a page\n  without breaking behavior: find patterns") == ["skill-yaml"]
assert skill_errors("nested", "description: ok\nmetadata:\n  origin: Based on: something") == ["skill-yaml"]
assert skill_errors("quoted", 'description: "Restyle: find patterns"\nmetadata:\n  origin: "Based on: x"') == []
assert skill_errors("block", "description: >\n  Restyle: find patterns\n\n  Not for: writing") == []
assert skill_errors("url", "description: See https://example.com/a for 10:30 runs  # note: ok") == []
assert skill_errors("max", 'description: "' + "x" * 1024 + '"') == []
assert skill_errors("long", 'description: "' + "x" * 1025 + '"') == ["skill-description-length"]
def size_errors(total):
    case = tmp / f"size-{total}"
    head = "---\nname: big\ndescription: ok\n---\n"
    write(case / "skills/big/SKILL.md", head + "x" * (total - len(head)))
    r = subprocess.run([sys.executable, str(validator), "--root", str(case), "--skip-bin", "--no-default-hooks", "--json"],
                       capture_output=True, text=True)
    return [e["check"] for e in json.loads(r.stdout)["errors"]]
assert size_errors(20_000) == [] and size_errors(20_001) == ["skill-size"]
assert skill_errors("long-block", "description: >\n" + "\n".join("  " + "x" * 99 for _ in range(11))) == ["skill-description-length"]
PY
[ $? -eq 0 ] && ok "harness-validate: bắt đủ 5 nhóm lỗi trên fixture âm tính, event đúng theo client" || bad "harness-validate: fixture âm tính thất bại"

echo; printf 'TỔNG: %d test · %d PASS · %d FAIL\n' "$T" "$((T-F))" "$F"
[ "$F" = 0 ]
