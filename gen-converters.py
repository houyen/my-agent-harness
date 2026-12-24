#!/usr/bin/env python3
"""gen-converters — đọc policy.yaml, SINH wiring cho từng vendor vào out/.

MỘT nguồn (policy.yaml) → nhiều adapter MỎNG. Mỗi file sinh ra có header GENERATED:
đừng sửa tay — sửa policy.yaml rồi chạy lại. Đây chính là "luồng cài đặt" B2/B3:
mỗi vendor được ghi WIRING native, KHÔNG vendor nào cần MCP.

Phân tầng:
  deny-được, dùng native + CLI : claude (hook→CLI) · opencode (permission.edit:deny) · antigravity (Deny-rule)
  deny-được, dùng PreToolUse   : codex (R20 · R22) · antigravity (R22 + luật git/.env trong bin/agy-hook.py)
  chỉ-nhắc (advisory text)      : cursor · kiro
  phủ MỌI vendor (sàn đảm bảo)  : pre-commit + CI (gọi CLI files mode)
"""
import dataclasses
import json
import os
import stat
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
POLICY = os.path.join(HERE, "policy.yaml")
OUT = os.path.join(HERE, "out")
# Đường gọi CLI trong các config sinh ra (chỉnh theo vị trí harness thực tế của bạn).
CLI = "harness/poc-vendor-neutral/bin/llmwiki-validate.py"
GEN = "# ⚙️  GENERATED FROM policy.yaml — đừng sửa tay; sửa policy.yaml rồi chạy gen-converters.py"


@dataclass(frozen=True)
class SurfaceSpec:
    """Static specification of one vendor surface (idea distilled from google-research/harness2)."""

    name: str
    enforcement: str
    always_on_files: tuple[str, ...]
    always_on_warn_chars: int | None
    always_on_truncate_bytes: int | None
    skill_dir: str | None
    skill_name_rule: str
    outputs: tuple[str, ...]
    hook_events: tuple[str, ...] = ()
    supports_decisions_log: bool = False


VENDOR_SURFACES: dict[str, SurfaceSpec] = {
    "claude": SurfaceSpec(
        name="claude",
        enforcement="hook+cli",
        always_on_files=("~/.claude/CLAUDE.md", "CLAUDE.md", ".claude/CLAUDE.md"),
        always_on_warn_chars=16_000,
        always_on_truncate_bytes=None,
        skill_dir="~/.claude/skills",
        skill_name_rule="must_match",
        outputs=("claude/settings.snippet.json",),
        hook_events=("PreToolUse", "PostToolUse", "SessionStart", "UserPromptSubmit", "Stop"),
        supports_decisions_log=True,
    ),
    "codex": SurfaceSpec(
        name="codex",
        enforcement="pretooluse",
        always_on_files=("$CODEX_HOME/AGENTS.md", "AGENTS.md"),
        always_on_warn_chars=8_000,
        always_on_truncate_bytes=32_768,
        skill_dir=".agents/skills",
        skill_name_rule="overrides_dir",
        outputs=("codex/hooks.json", "codex/AGENTS.snippet.md"),
        hook_events=("PreToolUse",),
        supports_decisions_log=True,
    ),
    "opencode": SurfaceSpec(
        name="opencode",
        enforcement="native+plugin",
        always_on_files=("AGENTS.md",),
        always_on_warn_chars=24_000,
        always_on_truncate_bytes=None,
        skill_dir=".opencode/skills",
        skill_name_rule="must_match",
        outputs=("opencode/opencode.json", "opencode/plugin/harness.js"),
        hook_events=(),
        supports_decisions_log=False,
    ),
    "antigravity": SurfaceSpec(
        name="antigravity",
        enforcement="pretooluse",
        always_on_files=(),
        always_on_warn_chars=None,
        always_on_truncate_bytes=None,
        skill_dir="~/.agents/skills",
        skill_name_rule="must_match",
        outputs=("antigravity/permissions.snippet.txt", "antigravity/hooks.json"),
        hook_events=("PreToolUse",),
        supports_decisions_log=True,
    ),
    "cursor": SurfaceSpec(
        name="cursor",
        enforcement="advisory",
        always_on_files=(".cursor/rules/harness.mdc",),
        always_on_warn_chars=None,
        always_on_truncate_bytes=None,
        skill_dir=None,
        skill_name_rule="none",
        outputs=("cursor/.cursor/rules/harness.mdc",),
        hook_events=(),
        supports_decisions_log=False,
    ),
    "kiro": SurfaceSpec(
        name="kiro",
        enforcement="advisory",
        always_on_files=(".kiro/steering/harness.md",),
        always_on_warn_chars=None,
        always_on_truncate_bytes=None,
        skill_dir=None,
        skill_name_rule="none",
        outputs=("kiro/.kiro/steering/harness.md",),
        hook_events=(),
        supports_decisions_log=False,
    ),
}


def print_surfaces(as_json=False):
    if as_json:
        payload = {k: dataclasses.asdict(v) for k, v in VENDOR_SURFACES.items()}
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    print(f"{'VENDOR':<13} {'ENFORCE':<14} {'ALWAYS-ON CAP':<15} {'DECISIONS':<10} {'OUTPUTS'}")
    for spec in VENDOR_SURFACES.values():
        cap = f"{spec.always_on_warn_chars:,}" if spec.always_on_warn_chars else "-"
        if spec.always_on_truncate_bytes:
            cap += f" (cut {spec.always_on_truncate_bytes // 1024}KB)"
        dec = "yes" if spec.supports_decisions_log else "no"
        print(f"{spec.name:<13} {spec.enforcement:<14} {cap:<15} {dec:<10} {', '.join(spec.outputs)}")


def write(rel, content):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  ✎ out/{rel}")


CODEX_SCRIPT = "harness/poc-vendor-neutral/bin/codex-hook.py"
CODEX_STATUS = "my-agent-harness PreToolUse"


def codex_hooks():
    missing = json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": f"my-agent-harness: thiếu {CODEX_SCRIPT}",
    }}, ensure_ascii=False)
    command = (
        'R=$(git rev-parse --show-toplevel 2>/dev/null) || R="$PWD"; '
        f'G="$R/{CODEX_SCRIPT}"; '
        f"""if [ -f "$G" ]; then exec python3 "$G"; else printf '%s' '{missing}'; fi"""
    )
    return [{"hooks": [{
        "type": "command", "command": command, "timeout": 15, "statusMessage": CODEX_STATUS,
    }]}]


def update_codex_hooks(path, snippet=None):
    """Replace only our PreToolUse command, even in a group shared with other hooks."""
    try:
        original = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        if snippet is None:
            return
        original = {}
    updated = dict(original)
    events = dict(updated.get("hooks", {}))
    previous_groups = events.get("PreToolUse", [])
    groups = []
    for group in previous_groups:
        hooks = [
            hook for hook in group["hooks"]
            if not (hook.get("statusMessage") == CODEX_STATUS
                    and CODEX_SCRIPT in hook.get("command", ""))
        ]
        if hooks or not group["hooks"]:
            groups.append({**group, "hooks": hooks})
    if snippet is None and groups == previous_groups:
        return
    if snippet is not None:
        groups.extend(json.loads(snippet.read_text(encoding="utf-8"))["hooks"]["PreToolUse"])
    if groups:
        events["PreToolUse"] = groups
    else:
        events.pop("PreToolUse", None)
    if events:
        updated["hooks"] = events
    else:
        updated.pop("hooks", None)
    if updated == original:
        return
    write_json_atomic(path, updated)


def write_json_atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as temp:
        temp_path = Path(temp.name)
        try:
            if path.exists():
                temp_path.chmod(stat.S_IMODE(path.stat().st_mode))
            json.dump(data, temp, ensure_ascii=False, indent=2)
            temp.write("\n")
            temp.close()
            temp_path.replace(path)
        finally:
            if temp_path.exists():
                temp_path.unlink()


AGY_HOOK_NAME = "harness-guard"
AGY_SCRIPT = "harness/poc-vendor-neutral/bin/agy-hook.py"


def agy_hooks():
    # agy chạy hook với cwd = thư mục chứa hooks.json (.agents/) → đường dẫn tương đối, commit vào repo được.
    command = (f'G="../{AGY_SCRIPT}"; if [ -f "$G" ]; then exec python3 "$G"; '
               """else printf '{"decision":"ask"}\\n'; fi""")
    return {AGY_HOOK_NAME: {"PreToolUse": [{
        "matcher": "run_command|view_file|view_file_outline|grep_search",
        "hooks": [{"type": "command", "command": command, "timeout": 10}],
    }]}}


def update_agy_hooks(path, install):
    """Thêm/gỡ đúng khóa harness-guard trong .agents/hooks.json, giữ nguyên hook khác."""
    try:
        original = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        original = {}
    except ValueError as exc:
        sys.exit(f"{path}: JSON hỏng, không sửa ({exc})")
    if not isinstance(original, dict):
        sys.exit(f"{path}: phải là JSON object, không sửa")
    updated = {k: v for k, v in original.items() if k != AGY_HOOK_NAME}
    if install:
        # agy bỏ CẢ file khi một khóa sai schema → hook của harness cũng im lặng theo, nên phải báo.
        for name, spec in updated.items():
            if not isinstance(spec, dict):
                print(f"{path}: khóa {name!r} sai schema, agy sẽ bỏ qua toàn bộ file; hãy sửa hoặc gỡ khóa này",
                      file=sys.stderr)
        updated.update(agy_hooks())
    if updated == original:
        return
    if updated:
        write_json_atomic(path, updated)
    else:
        path.unlink()


def main():
    if sys.argv[1:2] in (["--merge-agy-hooks"], ["--remove-agy-hooks"]):
        update_agy_hooks(Path(sys.argv[2]), install=sys.argv[1] == "--merge-agy-hooks")
        return
    if sys.argv[1:2] == ["--surfaces"]:
        print_surfaces(as_json="--json" in sys.argv[2:])
        return
    if sys.argv[1:2] == ["--merge-codex-hooks"]:
        update_codex_hooks(Path(sys.argv[2]), Path(sys.argv[3]))
        return
    if sys.argv[1:2] == ["--remove-codex-hooks"]:
        update_codex_hooks(Path(sys.argv[2]))
        return
    # --plan: xem trước hệ quả (luật/engine/out/ + dự án đã cài), KHÔNG ghi out/. Tham số còn lại chuyển nguyên.
    if len(sys.argv) > 1 and sys.argv[1] == "--plan":
        plan = os.path.join(HERE, "bin", "harness-plan.py")
        os.execv(sys.executable, [sys.executable, plan] + sys.argv[2:])
    try:
        import yaml
    except ImportError:
        sys.exit("gen-converters: cần pyyaml (pip install pyyaml)")
    with open(POLICY, encoding="utf-8") as f:
        policy = yaml.safe_load(f)
    rules = policy.get("rules", {})
    deny = {n: r for n, r in rules.items() if r.get("kind") == "deny_write"}
    deny_globs = [g for r in deny.values() for g in r.get("deny_write_globs", [])]
    statements = [f"- ({r.get('id')}) {r.get('statement')}" for r in rules.values()]

    print("gen-converters: sinh wiring từ policy.yaml →")

    # ---- 1. Claude — PreToolUse (lõi chặn) + hook sự kiện R4/R8/R19/R21/R22 ----
    EVT = "harness/poc-vendor-neutral/bin/harness-events.py"
    def _ev(c, t=15): return [{"type": "command", "command": c, "timeout": t}]
    # CHẶN-ĐƯỢC (PreToolUse/Stop): exec giữ exit 2 khi script chặn; file THIẾU → exit 0 (fail-open, không khoá cứng)
    def _block(f, a): return f'[ -f "$CLAUDE_PROJECT_DIR/{f}" ] && exec python3 "$CLAUDE_PROJECT_DIR/{f}" {a} || exit 0'
    # KHÔNG-CHẶN (PostToolUse/SessionStart/UserPromptSubmit): LUÔN exit 0 — file thiếu/lỗi KHÔNG bao giờ chặn input
    def _info(f, a): return f'python3 "$CLAUDE_PROJECT_DIR/{f}" {a} 2>/dev/null || true'
    # R4/R8/R19/R21/R22 — SINH hook từ hook_event rules trong policy.yaml (policy-drives-wiring).
    # Trước đây hardcode; giờ policy là nguồn DUY NHẤT cho cả semantics LẪN wiring.
    # blocking=true → _block (giữ exit 2); false → _info (luôn exit 0). matcher/timeout optional.
    hook_events = {}
    for r in rules.values():
        if r.get("kind") != "hook_event":
            continue
        ev, action = r.get("event"), r.get("event_action")
        if not ev or not action:
            continue   # hook_event thiếu field máy → bỏ qua; drift-test sẽ bắt (event không wired)
        cmd = _block(EVT, action) if r.get("blocking") else _info(EVT, action)
        entry = {"hooks": _ev(cmd, r.get("timeout", 15))}
        if r.get("matcher"):
            entry["matcher"] = r["matcher"]
        hook_events.setdefault(ev, []).append(entry)
    # PreToolUse = cổng content-rule (validator claude-hook), gồm R20 (+ deny_write nếu có) — giữ hardcode.
    # hook_event PreToolUse từ policy (vd R22) được NỐI SAU, không ghi đè cổng này.
    pre_tool = [{"matcher": "Write|Edit|MultiEdit|Bash", "hooks": _ev(_block(CLI, "claude-hook"))}]
    pre_tool += hook_events.pop("PreToolUse", [])
    claude = {
        "_generated": GEN,
        "hooks": {
            "PreToolUse": pre_tool,
            **hook_events,   # Stop(R21)/PostToolUse(R4)/SessionStart(R8)/UserPromptSubmit(R19) ← policy
        },
    }
    write(VENDOR_SURFACES["claude"].outputs[0], json.dumps(claude, ensure_ascii=False, indent=2) + "\n")

    # ---- 2. opencode (deny: permission.edit:deny NATIVE — không cần CLI lúc chạy) ----
    perm = {"*": "allow"}
    for g in deny_globs:
        perm[g] = "deny"
    opencode = {
        "$schema": "https://opencode.ai/config.json",
        "_generated": GEN,
        "permission": {"edit": perm},
    }
    write(VENDOR_SURFACES["opencode"].outputs[0], json.dumps(opencode, ensure_ascii=False, indent=2) + "\n")
    # plugin gọi CLI (cho luật permission-glob không diễn tả được, vd require_origin)
    plugin = f"""// {GEN}
// opencode plugin: gọi CÙNG CLI lõi cho các luật mà permission.edit không biểu diễn được.
export const HarnessPlugin = async ({{ $ }}) => ({{
  "tool.execute.before": async (input, output) => {{
    if (!["edit", "write", "patch"].includes(input.tool)) return;
    const path = (output.args && (output.args.filePath || output.args.path)) || "";
    const res = await $`python3 {CLI} path ${{path}}`.quiet().nothrow();
    if (res.exitCode === 2) throw new Error(res.stderr.toString() || "harness deny");
  }},
}});
"""
    write(VENDOR_SURFACES["opencode"].outputs[1], plugin)

    # ---- 3. Antigravity (deny: Permission Deny-rule theo path) ----
    ag = [GEN.replace("# ", "# "), "# Antigravity — Permissions › Deny tier (Deny > Ask > Allow).",
          "# Dán vào cấu hình Permissions của project; chặn TRƯỚC khi ghi.", "Deny:"]
    for g in deny_globs:
        ag.append(f"  - write_file({g})")
    write(VENDOR_SURFACES["antigravity"].outputs[0], "\n".join(ag) + "\n")
    write(VENDOR_SURFACES["antigravity"].outputs[1], json.dumps(agy_hooks(), ensure_ascii=False, indent=2) + "\n")

    # ---- 4. Codex PreToolUse + advisory snippets ----
    write(VENDOR_SURFACES["codex"].outputs[0], json.dumps({"hooks": {"PreToolUse": codex_hooks()}},
                                                          ensure_ascii=False, indent=2) + "\n")
    body = "\n".join(statements)
    cursor = f"""---
description: llmwiki harness rules (advisory — KHÔNG enforce; sàn đảm bảo là CI)
alwaysApply: true
---
{GEN}

# Quy tắc harness (bắt buộc tuân)
{body}

> ⚠️ Cursor không có hook chặn ghi-file trực tiếp → đây chỉ là NHẮC. Đảm bảo thật ở CI + pre-commit.
"""
    write(VENDOR_SURFACES["cursor"].outputs[0], cursor)
    write(VENDOR_SURFACES["codex"].outputs[1],
          f"<!-- {GEN} -->\n\n## Harness rules (advisory)\n{body}\n\n"
          f"> Codex: duyệt hook qua /hooks để bật R20 và R22 trong phiên.\n")
    write(VENDOR_SURFACES["kiro"].outputs[0],
          f"<!-- {GEN} -->\n---\ninclusion: always\n---\n\n# Harness rules (advisory)\n{body}\n\n"
          f"> Kiro steering hay bị bỏ qua → NHẮC thôi. Đảm bảo thật ở CI.\n")

    # ---- 5. SÀN: CI (gọi CLI files mode = layer repo) ----
    # CI chạy validator ĐÃ VENDORED trong repo (install.sh B0 luôn copy lõi vào harness/poc-vendor-neutral/).
    # Không clone repo harness: repo này private nên runner không clone được (bài học CI đỏ 2026-09-29),
    # và bản vendored chính là phiên bản đã cài/commit → ghim phiên bản bằng chính git của repo đích.
    # Đây là SÀN đảm bảo — không fail-open: thiếu engine thì CI đỏ đúng nghĩa.
    ci = f"""# {GEN.lstrip('# ')}
name: harness
on: [pull_request, push]
jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: {{ fetch-depth: 0 }}
      - uses: actions/setup-python@v5
        with: {{ python-version: '3.x' }}
      - run: pip install pyyaml
      - name: harness validator (layer=repo, engine vendored trong repo) trên file .md đổi
        run: |
          set -euo pipefail
          base="${{{{ github.event.pull_request.base.sha || github.event.before }}}}"
          # push đầu tiên lên nhánh mới: before = 000…0 → kiểm file của commit HEAD.
          # base khác 0 mà không có trong lịch sử (force-push…) → ĐỎ, không coi là "không đổi gì".
          # --diff-filter=d: bỏ file đã xoá (validator files báo lỗi file không tồn tại).
          if [ -z "$base" ] || [ "$base" = "0000000000000000000000000000000000000000" ]; then
            changed=$(git diff-tree --no-commit-id --name-only -r --diff-filter=d HEAD)
          elif git cat-file -e "$base^{{commit}}" 2>/dev/null; then
            changed=$(git diff --name-only --diff-filter=d "$base" HEAD)
          else
            echo "::error::base $base không có trong lịch sử repo — không xác định được file đổi"; exit 1
          fi
          files=$(printf '%s\\n' "$changed" | grep -E '\\.md$' || true)
          [ -z "$files" ] && {{ echo "no changed .md"; exit 0; }}
          python3 {CLI} files $files
"""
    write("ci/harness.yml", ci)

    # ---- 5b. CRON: wiki-refresh (distill openwiki 2026-07-06) ----
    # Giữ wiki khớp code KHÔNG cần người trông: cổng no-op TẤT ĐỊNH (wiki-sync.py,
    # 0 token) chạy trước — không drift thì kết thúc miễn phí; có drift thì (tuỳ chọn,
    # cần secret ANTHROPIC_API_KEY) gọi LLM sửa surgical, rồi mở PR CHỈ diff wiki cho
    # người review. Không có key vẫn hữu ích: PR mang cờ code-drift trong stale.json
    # để phiên làm việc kế tiếp rà (degrade tử tế, không fail-open im lặng).
    wr = f"""# {GEN.lstrip('# ')}
name: wiki-refresh
on:
  workflow_dispatch:
  schedule:
    - cron: "0 1 * * *"        # 08:00 VN hằng ngày — chỉnh theo nhịp dự án
permissions:
  contents: write
  pull-requests: write
env:
  HARNESS_REPO: https://github.com/houyen/my-agent-harness.git
  HARNESS_REF: main            # pin phiên bản harness: nhánh / tag / commit SHA
jobs:
  refresh:
    runs-on: ubuntu-latest
    env:
      ANTHROPIC_API_KEY: ${{{{ secrets.ANTHROPIC_API_KEY }}}}   # không đặt secret → bước LLM tự bỏ qua
    steps:
      - uses: actions/checkout@v4
        with: {{ fetch-depth: 0 }}
      - uses: actions/setup-python@v5
        with: {{ python-version: '3.x' }}
      - name: self-install harness global trên runner (v4 — repo không mang engine)
        run: |
          git clone --depth 1 -b "$HARNESS_REF" "$HARNESS_REPO" "$RUNNER_TEMP/harness-src"
          bash "$RUNNER_TEMP/harness-src/harness/scripts/install-harness.sh" --global
      - name: cổng no-op tất định (0 token) — code có đổi kể từ neo wiki?
        id: drift
        run: |
          set +e
          python3 "$HOME/.claude/harness/harness/scripts/wiki-sync.py" --check --json --root .
          rc=$?
          set -e
          case "$rc" in
            0) echo "status=current" >> "$GITHUB_OUTPUT" ;;
            2|3) echo "status=drift" >> "$GITHUB_OUTPUT" ;;
            *) exit "$rc" ;;
          esac
      - name: LLM sửa wiki surgical (/lint) — chỉ chạy khi có drift VÀ có key
        if: steps.drift.outputs.status == 'drift' && env.ANTHROPIC_API_KEY != ''
        run: |
          npm install -g @anthropic-ai/claude-code
          claude -p "Chạy skill /lint: bước 0 wiki-sync đã cờ code-drift trong llmwiki/wiki/stale.json. Lập docs-impact-plan rồi sửa SURGICAL đúng trang bị ảnh hưởng (soft diff budget, cấm formatting-only). Xong chạy: python3 ~/.claude/harness/harness/scripts/wiki-sync.py --mark-synced --root ." \\
            --allowedTools "Read,Write,Edit,Bash,Grep,Glob"
      - name: mở PR chỉ diff wiki (người review là chốt cuối)
        if: steps.drift.outputs.status == 'drift'
        uses: peter-evans/create-pull-request@v7
        with:
          add-paths: llmwiki/wiki
          branch: wiki-refresh/update
          commit-message: "docs(wiki): wiki-refresh tự động (neo wiki-sync)"
          title: "docs(wiki): wiki-refresh — đồng bộ wiki với code"
          body: |
            PR tự động từ workflow wiki-refresh.
            - Có `ANTHROPIC_API_KEY`: wiki đã được LLM rà + sửa surgical, neo đã chốt.
            - Không có key: PR chỉ mang cờ `code-drift` trong `stale.json` — mở phiên
              Claude local chạy /lint để rà, hoặc thêm secret để tự động hoá trọn.
"""
    write("ci/wiki-refresh.yml", wr)

    # ---- 6. SÀN: pre-commit (gọi CLI files mode) ----
    pc = f"""# {GEN.lstrip('# ')}
# Thêm vào .pre-commit-config.yaml của project:
- repo: local
  hooks:
    - id: llmwiki-harness
      name: llmwiki harness validator (layer=repo)
      entry: python3 {CLI} files
      language: system
      files: '\\.md$'
"""
    write("pre-commit-snippet.yaml", pc)

    print("Xong. Tất cả sinh từ 1 policy.yaml. Sửa luật ở policy.yaml → chạy lại file này.")


if __name__ == "__main__":
    main()
