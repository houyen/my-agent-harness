#!/usr/bin/env python3
"""Static validator for harness skills, agents, scripts, and hook JSON schemas.

Read-only (uses compile() instead of py_compile so no .pyc files are written).
Checks inspired by google-research/harness2 (core/tree.py):
  1. Python syntax check for bin/**/*.py and skills/*/scripts/*.py.
  2. Skill script reference check: scripts referenced in SKILL.md / references/*.md exist.
  3. Skill frontmatter check (name matches directory — prevents Codex silent override — and description),
     values a strict YAML parser would reject, and the 1,024-character description limit of the Agent Skills spec.
     SKILL.md must stay within 20,000 bytes so it survives context compaction.
  4. Agent frontmatter check (agents/*.md: name matches stem, non-empty description).
  5. Hook JSON schema check (out/codex/hooks.json, out/claude/settings.snippet.json, or --hooks-file):
     valid JSON, PascalCase known events, matcher-group lists, type=="command", non-empty command.

Usage:
  harness-validate.py [--root DIR] [--skills-dir DIR] [--hooks-file FILE ...]
                      [--no-default-hooks] [--skip-bin] [--json]
Exit: 0 if clean, 1 if any check fails.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

# Tên event theo docs chính thức của từng client, đối chiếu 2026-12-20:
# https://code.claude.com/docs/en/hooks · https://developers.openai.com/codex/hooks
CLAUDE_HOOK_EVENTS = frozenset({
    "SessionStart", "Setup", "UserPromptSubmit", "UserPromptExpansion", "PreSkillShellCommand", "PreToolUse",
    "PermissionRequest", "PermissionDenied", "PostToolUse", "PostToolUseFailure", "PostToolBatch",
    "Notification", "MessageDisplay", "SubagentStart", "SubagentStop", "TaskCreated", "TaskCompleted", "Stop",
    "StopFailure", "Interrupt", "TeammateIdle", "InstructionsLoaded", "ConfigChange", "CwdChanged",
    "DirectoryAdded", "FileChanged", "WorktreeCreate", "WorktreeRemove", "PreCompact", "PostCompact",
    "PreModelSwitch", "PostModelSwitch", "Elicitation", "ElicitationResult", "SessionEnd",
})
CODEX_HOOK_EVENTS = frozenset({
    "PreToolUse", "PermissionRequest", "PostToolUse", "PreCompact", "PostCompact", "UserPromptSubmit",
    "SubagentStop", "Stop", "PreModelRequest", "PostModelRequest", "Interrupt", "SessionStart",
    "SubagentStart", "SessionEnd",
})

FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", re.S)
INSTALLED_SCRIPT_RE = re.compile(
    r"~/(?:\.claude|\.agents)/skills/([a-z0-9][a-z0-9_-]*)/(scripts/[A-Za-z0-9_.\-]*[A-Za-z0-9])"
)
SKILL_DIR_SCRIPT_RE = re.compile(r"<skill-dir>/(scripts/[A-Za-z0-9_.\-]*[A-Za-z0-9])")
MD_LINK_SCRIPT_RE = re.compile(
    r"\]\(((?:\.\./)*[a-z0-9_-]*/?scripts/[A-Za-z0-9_.\-]*[A-Za-z0-9])\)"
)
FM_KEY_RE = re.compile(r"^([ \t]*)([A-Za-z_][\w-]*):(?:[ \t]+(.*))?$")
QUOTED_RE = re.compile(r"""("(?:[^"\\]|\\.)*"|'(?:[^']|'')*')\s*(?:\s#.*)?""", re.S)
MAX_DESCRIPTION = 1024
# Sau khi compact, Claude Code chỉ giữ 5.000 token đầu của mỗi skill (https://code.claude.com/docs/en/skills).
# 20.000 byte là ước lượng cho 5.000 token tiếng Anh; phần dài hơn chuyển sang references/.
MAX_SKILL_BYTES = 20_000
LOCAL_SCRIPT_RE = re.compile(
    r"(?<![A-Za-z0-9_./~>])scripts/([A-Za-z0-9_.\-]+\.(?:py|js|mjs|cjs|sh))\b"
)


def _strip_quotes(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1].strip()
    return value


def _frontmatter(text: str) -> str | None:
    match = FRONTMATTER_RE.match(text)
    return match.group(1) if match else None


def _fm_field(fm: str, key: str) -> str | None:
    match = re.search(rf"^{re.escape(key)}:[ \t]*(.*)$", fm, re.M)
    if not match:
        return None
    raw = match.group(1).strip()
    if raw in (">", "|", ">-", "|-"):
        # Multi-line YAML block scalar: check that at least one indented content line follows.
        rest = fm[match.end() :]
        for line in rest.splitlines():
            if not line.strip():
                continue
            if line.startswith((" ", "\t")):
                return line.strip()
            break
        return ""
    return _strip_quotes(raw)


def _scan_frontmatter(fm: str) -> tuple[list[str], str]:
    """Return `(YAML problems, description text)`.

    Not a YAML parser (stdlib only): it covers the mistakes Claude Code tolerates but strict parsers reject,
    namely `: ` inside an unquoted value and text outside the closing quote.
    """
    problems: list[str] = []
    description = ""
    lines = fm.splitlines()
    i = 0
    while i < len(lines):
        match = FM_KEY_RE.match(lines[i])
        i += 1
        if not match:
            continue
        indent, key, value = len(match.group(1)), match.group(2), (match.group(3) or "").strip()
        if not value or value.startswith("#"):
            continue  # Mapping cha: các dòng con được xét ở vòng sau.
        # Dòng thụt sâu hơn (hoặc trống) là phần nối tiếp của giá trị này.
        rest: list[str] = []
        while i < len(lines) and (not lines[i].strip() or len(lines[i]) - len(lines[i].lstrip()) > indent):
            rest.append(lines[i].strip())
            i += 1
        if value[0] in "|>":
            text = " ".join(rest).strip()
        else:
            text = " ".join([value, *rest]).strip()
            if value[0] in "\"'":
                quoted = QUOTED_RE.fullmatch(text)
                if quoted:
                    text = quoted.group(1)[1:-1]
                else:
                    problems.append(f"`{key}:` có dấu nháy không đóng đúng chỗ")
            elif value[0] not in "[{":
                text = re.split(r"\s#", text, maxsplit=1)[0].rstrip()
                if re.search(r":(?:\s|$)", text):
                    problems.append(f"`{key}:` chứa dấu hai chấm mà không đặt trong ngoặc kép")
        if indent == 0 and key == "description":
            description = text
    return problems, description


def _is_placeholder(path_str: str) -> bool:
    return "<" in path_str or ">" in path_str or "*" in path_str


def validate_py_syntax(files: list[Path], base: Path) -> tuple[int, list[dict]]:
    checked = 0
    errors: list[dict] = []
    for path in sorted(files):
        if "__pycache__" in path.parts or not path.is_file():
            continue
        checked += 1
        rel = str(path.relative_to(base))
        try:
            src = path.read_text(encoding="utf-8")
            compile(src, rel, "exec")
        except (OSError, UnicodeDecodeError, SyntaxError, ValueError) as exc:
            if isinstance(exc, SyntaxError):
                detail = f"SyntaxError: {exc.msg} (line {exc.lineno})"
            else:
                detail = f"{type(exc).__name__}: {exc}"
            errors.append({"check": "py-compile", "target": rel, "detail": detail})
    return checked, errors


def validate_skills(skills_dir: Path) -> tuple[dict[str, int], list[dict]]:
    counts = {"skills": 0, "script_refs": 0}
    errors: list[dict] = []
    if not skills_dir.is_dir():
        return counts, errors

    skills_root = skills_dir.resolve()
    skill_dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith("."))

    for sdir in skill_dirs:
        counts["skills"] += 1
        skill_name = sdir.name
        skill_md = sdir / "SKILL.md"
        rel_md = f"{skill_name}/SKILL.md"
        if not skill_md.is_file():
            errors.append({"check": "skill-frontmatter", "target": rel_md, "detail": "thiếu SKILL.md"})
            continue

        text = skill_md.read_text(encoding="utf-8", errors="replace")
        size = skill_md.stat().st_size
        if size > MAX_SKILL_BYTES:
            errors.append(
                {
                    "check": "skill-size",
                    "target": rel_md,
                    "detail": f"SKILL.md dài {size} byte, tối đa {MAX_SKILL_BYTES}; chuyển phần tham khảo sang references/",
                }
            )
        fm = _frontmatter(text)
        if fm is None:
            errors.append(
                {"check": "skill-frontmatter", "target": rel_md, "detail": "thiếu YAML frontmatter (--- ... ---)"}
            )
        else:
            fm_name = _fm_field(fm, "name")
            if fm_name != skill_name:
                errors.append(
                    {
                        "check": "skill-frontmatter",
                        "target": rel_md,
                        "detail": (
                            f"frontmatter name={fm_name!r} không khớp thư mục {skill_name!r} "
                            "(Codex ghi đè tên thư mục bằng name:, làm gãy trigger)"
                        ),
                    }
                )
            fm_desc = _fm_field(fm, "description")
            if not fm_desc:
                errors.append(
                    {
                        "check": "skill-frontmatter",
                        "target": rel_md,
                        "detail": "thiếu hoặc rỗng `description:` trong frontmatter (skill bị bỏ qua im lặng)",
                    }
                )
            problems, description = _scan_frontmatter(fm)
            for problem in problems:
                errors.append(
                    {"check": "skill-yaml", "target": rel_md, "detail": f"{problem} (parser YAML chặt sẽ từ chối)"}
                )
            if len(description) > MAX_DESCRIPTION:
                errors.append(
                    {
                        "check": "skill-description-length",
                        "target": rel_md,
                        "detail": f"description dài {len(description)} ký tự, tối đa {MAX_DESCRIPTION}",
                    }
                )

        # Scan SKILL.md and references/*.md for script references.
        md_files = [skill_md]
        refs_dir = sdir / "references"
        if refs_dir.is_dir():
            md_files.extend(sorted(refs_dir.rglob("*.md")))

        for md_path in md_files:
            md_text = md_path.read_text(encoding="utf-8", errors="replace")
            rel_doc = str(md_path.relative_to(skills_dir))
            seen: set[tuple[str, Path]] = set()

            for match in INSTALLED_SCRIPT_RE.finditer(md_text):
                target_skill, rel_script = match.groups()
                if _is_placeholder(rel_script):
                    continue
                resolved = skills_dir / target_skill / rel_script
                seen.add((match.group(0), resolved))

            for match in SKILL_DIR_SCRIPT_RE.finditer(md_text):
                rel_script = match.group(1)
                if _is_placeholder(rel_script):
                    continue
                resolved = sdir / rel_script
                seen.add((match.group(0), resolved))

            for match in MD_LINK_SCRIPT_RE.finditer(md_text):
                link = match.group(1)
                if _is_placeholder(link):
                    continue
                resolved = (md_path.parent / link).resolve()
                seen.add((link, resolved))

            md_body = FRONTMATTER_RE.sub("", md_text, count=1)
            for match in LOCAL_SCRIPT_RE.finditer(md_body):
                rel_script = f"scripts/{match.group(1)}"
                if _is_placeholder(rel_script):
                    continue
                start = max(0, match.start() - 32)
                prefix = md_body[start : match.start()]
                if prefix.endswith(("/", "~/", "skills/")):
                    continue
                # Skip if already covered as part of an installed/skill-dir/markdown-link match.
                if any(
                    rel_script in raw and (sdir / rel_script).resolve() == tgt.resolve()
                    for raw, tgt in seen
                ):
                    continue
                resolved = sdir / rel_script
                seen.add((rel_script, resolved))

            for raw_ref, resolved in sorted(seen, key=lambda item: item[0]):
                counts["script_refs"] += 1
                try:
                    real = resolved.resolve()
                    inside = real == skills_root or skills_root in real.parents
                except OSError:
                    inside = False
                    real = resolved
                if not inside or not real.is_file():
                    errors.append(
                        {
                            "check": "script-ref",
                            "target": rel_doc,
                            "detail": f"tham chiếu `{raw_ref}` nhưng không tìm thấy file tại {resolved}",
                        }
                    )

    return counts, errors


def validate_agents(agents_dir: Path) -> tuple[int, list[dict]]:
    checked = 0
    errors: list[dict] = []
    if not agents_dir.is_dir():
        return checked, errors

    for path in sorted(agents_dir.glob("*.md")):
        checked += 1
        rel = f"agents/{path.name}"
        text = path.read_text(encoding="utf-8", errors="replace")
        fm = _frontmatter(text)
        if fm is None:
            errors.append({"check": "agent-frontmatter", "target": rel, "detail": "thiếu YAML frontmatter"})
            continue
        fm_name = _fm_field(fm, "name")
        if fm_name != path.stem:
            errors.append(
                {
                    "check": "agent-frontmatter",
                    "target": rel,
                    "detail": f"frontmatter name={fm_name!r} không khớp tên file {path.stem!r}",
                }
            )
        if not _fm_field(fm, "description"):
            errors.append({"check": "agent-frontmatter", "target": rel, "detail": "thiếu `description:`"})
    return checked, errors


def hook_events_for(path: Path) -> tuple[str, frozenset[str]]:
    """Client và tập event suy từ đường dẫn; không rõ client thì nhận tên của cả hai."""
    parts = path.parts
    if ".codex" in parts or path.parent.name == "codex":
        return "Codex", CODEX_HOOK_EVENTS
    if ".claude" in parts or path.parent.name == "claude":
        return "Claude Code", CLAUDE_HOOK_EVENTS
    return "Claude Code hoặc Codex", CLAUDE_HOOK_EVENTS | CODEX_HOOK_EVENTS


def validate_hooks_data(data: object, label: str, client: str, known: frozenset[str]) -> list[dict]:
    """Validate a parsed hooks JSON object against the event names of its client."""
    errors: list[dict] = []
    if not isinstance(data, dict):
        return [{"check": "hooks-schema", "target": label, "detail": "gốc JSON phải là object"}]
    hooks = data.get("hooks")
    if not isinstance(hooks, dict) or not hooks:
        return [
            {
                "check": "hooks-schema",
                "target": label,
                "detail": 'cần object `{"hooks": {"<Event>": [...]}}` không rỗng',
            }
        ]
    for event, groups in hooks.items():
        if event not in known:
            errors.append(
                {
                    "check": "hooks-schema",
                    "target": label,
                    "detail": (
                        f"event {event!r} không có trong danh sách event đã biết của {client}; "
                        f"cần PascalCase trong: {', '.join(sorted(known))}"
                    ),
                }
            )
            continue
        if not isinstance(groups, list) or not groups:
            errors.append(
                {
                    "check": "hooks-schema",
                    "target": label,
                    "detail": f"{event} phải là danh sách (list) các matcher group không rỗng",
                }
            )
            continue
        for idx, group in enumerate(groups):
            if not isinstance(group, dict) or not isinstance(group.get("hooks"), list) or not group["hooks"]:
                errors.append(
                    {
                        "check": "hooks-schema",
                        "target": label,
                        "detail": f"{event}[{idx}] cần danh sách `hooks` không rỗng",
                    }
                )
                continue
            for h_idx, hook in enumerate(group["hooks"]):
                if not isinstance(hook, dict):
                    errors.append(
                        {
                            "check": "hooks-schema",
                            "target": label,
                            "detail": f"{event}[{idx}].hooks[{h_idx}] phải là object",
                        }
                    )
                    continue
                if hook.get("type") != "command":
                    errors.append(
                        {
                            "check": "hooks-schema",
                            "target": label,
                            "detail": (
                                f'{event}[{idx}].hooks[{h_idx}] có type={hook.get("type")!r}; '
                                'chỉ hỗ trợ type="command"'
                            ),
                        }
                    )
                cmd = hook.get("command")
                if not isinstance(cmd, str) or not cmd.strip():
                    errors.append(
                        {
                            "check": "hooks-schema",
                            "target": label,
                            "detail": f"{event}[{idx}].hooks[{h_idx}] thiếu hoặc rỗng `command`",
                        }
                    )
                if "timeout" in hook:
                    timeout = hook["timeout"]
                    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
                        errors.append(
                            {
                                "check": "hooks-schema",
                                "target": label,
                                "detail": f"{event}[{idx}].hooks[{h_idx}] timeout không hợp lệ ({timeout!r})",
                            }
                        )
    return errors


def validate_hooks_file(path: Path, base: Path | None = None) -> list[dict]:
    label = str(path.relative_to(base)) if base and path.is_relative_to(base) else str(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [{"check": "hooks-schema", "target": label, "detail": f"JSON lỗi: {exc}"}]
    return validate_hooks_data(data, label, *hook_events_for(path))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--skills-dir", type=Path, help="mặc định <root>/skills")
    parser.add_argument("--hooks-file", type=Path, action="append", default=[], help="kiểm thêm file hooks JSON")
    parser.add_argument("--no-default-hooks", action="store_true", help="không tự quét out/codex & out/claude")
    parser.add_argument("--skip-bin", action="store_true", help="bỏ qua py_compile cho bin/")
    parser.add_argument("--json", action="store_true", help="in báo cáo JSON")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    skills_dir = (args.skills_dir or (root / "skills")).resolve()

    errors: list[dict] = []

    py_files: list[Path] = []
    if not args.skip_bin and (root / "bin").is_dir():
        py_files.extend((root / "bin").rglob("*.py"))
    if skills_dir.is_dir():
        py_files.extend(skills_dir.glob("*/scripts/*.py"))
    py_checked, py_errs = validate_py_syntax(py_files, root if skills_dir.is_relative_to(root) else skills_dir.parent)
    errors.extend(py_errs)

    skill_counts, skill_errs = validate_skills(skills_dir)
    errors.extend(skill_errs)

    agents_checked, agent_errs = validate_agents(root / "agents")
    errors.extend(agent_errs)

    hook_files: list[Path] = []
    if not args.no_default_hooks:
        for rel in ("out/codex/hooks.json", "out/claude/settings.snippet.json"):
            candidate = root / rel
            if candidate.is_file():
                hook_files.append(candidate)
    hook_files.extend(p.resolve() for p in args.hooks_file)
    for hf in hook_files:
        errors.extend(validate_hooks_file(hf, root))

    summary = {
        "ok": not errors,
        "checked": {
            "py_files": py_checked,
            "skills": skill_counts["skills"],
            "script_refs": skill_counts["script_refs"],
            "agents": agents_checked,
            "hook_files": len(hook_files),
        },
        "errors": errors,
    }
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        c = summary["checked"]
        if errors:
            for err in errors:
                print(f"FAIL [{err['check']}] {err['target']}: {err['detail']}")
        print(
            f"validate: {'OK' if not errors else f'FAIL ({len(errors)} lỗi)'} · "
            f"{c['py_files']} py · {c['skills']} skills · {c['script_refs']} script_refs · "
            f"{c['agents']} agents · {c['hook_files']} hooks"
        )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
