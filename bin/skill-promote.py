#!/usr/bin/env python3
"""Safe skill promotion, versioned snapshotting, and 1-command rollback for skills/.

Subcommands:
  skill-promote.py check <skill-dir> [--root DIR] [--allow-untested] [--json]
  skill-promote.py promote <skill-dir> --reason "..." [--root DIR] [--snapshot-dir DIR]
                           [--allow-untested] [--dry-run] [--json]
  skill-promote.py history [<name>] [--root DIR] [--snapshot-dir DIR] [--json]
  skill-promote.py rollback <name> [--to <snapshot-id>] [--root DIR] [--snapshot-dir DIR]
                            [--dry-run] [--json]

Python 3 stdlib-only. Exit 0 on success, 1 on blocking failure or error.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_ROOT = SCRIPT_DIR.parent

CODE_SCRIPT_EXTS = frozenset({".py", ".sh", ".js", ".mjs", ".cjs", ".ts"})
IGNORED_NAMES = frozenset({".DS_Store", "__pycache__"})
FRONTMATTER_RE = re.compile(r"\A---\r?\n.*?\r?\n---(?:\r?\n|\Z)", re.S)
VERIFY_HEADING_RE = re.compile(r"(?:test|verify|verification|kiểm\s*chứng|smoke)", re.IGNORECASE)
ATX_HEADING_RE = re.compile(r"^\s*(#{1,6})\s+(.+?)\s*#*\s*$")
FENCE_OPEN_RE = re.compile(r"^\s*(`{3,}|~{3,})")
SHA256_LINE_RE = re.compile(r"^([0-9a-fA-F]{64}) [ *](.+)$")
SNAP_ID_RE = re.compile(r"^(\d{8}T\d{6}Z)-[0-9a-f]{8}(?:-(\d+))?$")
INSTALLED_REF_IN_DETAIL_RE = re.compile(
    r"`~/(?:\.claude|\.agents)/skills/([a-z0-9][a-z0-9_-]*)/(scripts/[A-Za-z0-9_.\-]*[A-Za-z0-9])`"
)


def _is_valid_sibling_script_ref(err: dict, skill_name: str, root: Path) -> bool:
    """Allow cross-skill script refs in isolated temp validation if the target exists in <root>/skills/."""
    if err.get("check") != "script-ref":
        return False
    m = INSTALLED_REF_IN_DETAIL_RE.search(err.get("detail", ""))
    if not m:
        return False
    target_skill, rel_script = m.groups()
    if target_skill == skill_name:
        return False
    skills_root = (root / "skills").resolve()
    try:
        candidate = (skills_root / target_skill / rel_script).resolve()
    except OSError:
        return False
    return skills_root in candidate.parents and candidate.is_file()


def _is_ignored(path: Path) -> bool:
    if path.name in IGNORED_NAMES or path.suffix == ".pyc":
        return True
    return "__pycache__" in path.parts


def _copy_ignore(_directory: str, names: list[str]) -> set[str]:
    return {n for n in names if n in IGNORED_NAMES or n.endswith(".pyc")}


def _validate_skill_name(name: str) -> str | None:
    if not name or name in (".", "..") or "/" in name or "\\" in name or "\0" in name:
        return f"tên skill không hợp lệ: {name!r}"
    return None


def _resolve_tool(root: Path, filename: str) -> Path:
    candidate = root / "bin" / filename
    if candidate.is_file():
        return candidate
    return SCRIPT_DIR / filename


def _tool_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    if path.is_symlink():
        h.update(b"symlink:")
        h.update(os.readlink(path).encode("utf-8", errors="surrogateescape"))
        return h.hexdigest()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_tree_hashes(skill_dir: Path) -> tuple[str, dict[str, str]]:
    """Compute deterministic (tree_sha256, {rel_posix: file_sha256}) over skill_dir."""
    files: dict[str, str] = {}
    for path in skill_dir.rglob("*"):
        rel_path = path.relative_to(skill_dir)
        if _is_ignored(rel_path):
            continue
        if path.is_dir() and not path.is_symlink():
            continue
        rel_str = rel_path.as_posix()
        files[rel_str] = _sha256_file(path)

    sorted_items = sorted(files.items(), key=lambda item: item[0].encode("utf-8"))
    ordered_files = dict(sorted_items)
    payload = "".join(f"{sha}  {rel}\n" for rel, sha in sorted_items).encode("utf-8")
    tree_sha = hashlib.sha256(payload).hexdigest()
    return tree_sha, ordered_files


def _has_verify_section_with_code(skill_md: Path) -> bool:
    """Return True if SKILL.md has a Test/Verify/Kiểm chứng/Smoke heading with a non-empty code fence."""
    try:
        text = skill_md.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    body = FRONTMATTER_RE.sub("", text, count=1)

    in_fence_char: str | None = None
    in_fence_len = 0
    verify_level: int | None = None
    fence_in_verify = False
    fence_has_content = False

    for line in body.splitlines():
        if in_fence_char is None:
            fm = FENCE_OPEN_RE.match(line)
            if fm:
                token = fm.group(1)
                in_fence_char = token[0]
                in_fence_len = len(token)
                if verify_level is not None:
                    fence_in_verify = True
                    fence_has_content = False
                continue

            hm = ATX_HEADING_RE.match(line)
            if hm:
                level = len(hm.group(1))
                title = hm.group(2)
                if VERIFY_HEADING_RE.search(title):
                    verify_level = level
                elif verify_level is not None and level <= verify_level:
                    verify_level = None
        else:
            stripped = line.strip()
            if (
                len(stripped) >= in_fence_len
                and set(stripped) == {in_fence_char}
            ):
                if fence_in_verify and fence_has_content:
                    return True
                in_fence_char = None
                in_fence_len = 0
                fence_in_verify = False
                fence_has_content = False
            elif fence_in_verify and stripped:
                fence_has_content = True

    return False


def _find_verification_artifact(skill_dir: Path, skill_name: str, root: Path) -> str | None:
    """Return description of first found verification artifact, or None."""
    for path in sorted(skill_dir.rglob("*")):
        rel = path.relative_to(skill_dir)
        if _is_ignored(rel) or path.is_dir():
            continue
        name = path.name
        low_name = name.lower()
        parent_parts = rel.parts[:-1]

        if fnmatch.fnmatch(low_name, "example*.md"):
            return rel.as_posix()
        if "tests" in parent_parts:
            return rel.as_posix()
        if name.startswith("test_"):
            return rel.as_posix()
        if fnmatch.fnmatch(name, "*_test.*"):
            return rel.as_posix()
        if "fixtures" in parent_parts:
            return rel.as_posix()

    root_test = root / f"test-{skill_name}.sh"
    if root_test.is_file():
        return root_test.name

    skill_ref = f"skills/{skill_name}/"
    for cand in sorted(root.glob("test-*.sh")):
        if not cand.is_file():
            continue
        try:
            if skill_ref in cand.read_text(encoding="utf-8", errors="replace"):
                return cand.name
        except OSError:
            continue

    eval_fixtures_dir = root / "evals" / "fixtures"
    if eval_fixtures_dir.is_dir():
        matches = sorted(eval_fixtures_dir.glob(f"{skill_name}*"))
        if matches:
            return f"evals/fixtures/{matches[0].name}"

    if _has_verify_section_with_code(skill_dir / "SKILL.md"):
        return "SKILL.md (Test/Verify section)"

    return None


def run_check(skill_dir_arg: Path, root: Path, allow_untested: bool = False) -> dict:
    """Run all 4 promotion gates on skill_dir_arg and return structured result."""
    errors: list[dict] = []
    warnings: list[dict] = []

    raw_dir = skill_dir_arg
    resolved_dir = raw_dir.resolve()
    skill_name = resolved_dir.name

    if not raw_dir.exists() or not raw_dir.is_dir():
        errors.append(
            {
                "gate": "input",
                "check": "skill-dir",
                "target": str(raw_dir),
                "detail": "thư mục skill không tồn tại",
            }
        )
        return {
            "ok": False,
            "skill": skill_name,
            "errors": errors,
            "warnings": warnings,
            "has_scripts": False,
        }

    name_err = _validate_skill_name(skill_name)
    if name_err:
        errors.append(
            {
                "gate": "input",
                "check": "skill-dir",
                "target": str(raw_dir),
                "detail": name_err,
            }
        )
        return {
            "ok": False,
            "skill": skill_name,
            "errors": errors,
            "warnings": warnings,
            "has_scripts": False,
        }

    skill_md = resolved_dir / "SKILL.md"
    if not skill_md.is_file():
        errors.append(
            {
                "gate": "input",
                "check": "skill-dir",
                "target": f"{skill_name}/SKILL.md",
                "detail": "thiếu SKILL.md trong thư mục skill",
            }
        )
        return {
            "ok": False,
            "skill": skill_name,
            "errors": errors,
            "warnings": warnings,
            "has_scripts": False,
        }

    # Gate 1: Static validation via bin/harness-validate.py in an isolated temp dir.
    validator = _resolve_tool(root, "harness-validate.py")
    if not validator.is_file():
        errors.append(
            {
                "gate": "validate",
                "check": "harness-validate",
                "target": str(validator),
                "detail": "không tìm thấy bin/harness-validate.py",
            }
        )
    else:
        with tempfile.TemporaryDirectory(prefix="skill-promote-check-") as tmp_str:
            tmp_root = Path(tmp_str)
            tmp_skills = tmp_root / "skills"
            tmp_skills.mkdir(parents=True, exist_ok=True)
            shutil.copytree(
                resolved_dir,
                tmp_skills / skill_name,
                symlinks=True,
                ignore=_copy_ignore,
            )
            cmd = [
                sys.executable,
                str(validator),
                "--root",
                str(tmp_root),
                "--skills-dir",
                str(tmp_skills),
                "--skip-bin",
                "--no-default-hooks",
                "--json",
            ]
            res = subprocess.run(cmd, capture_output=True, text=True, env=_tool_env())
            parsed_ok = False
            if res.stdout.strip():
                try:
                    vdata = json.loads(res.stdout)
                    parsed_ok = True
                    for err in vdata.get("errors", []):
                        if _is_valid_sibling_script_ref(err, skill_name, root):
                            continue
                        errors.append(
                            {
                                "gate": "validate",
                                "check": err.get("check", "validate"),
                                "target": err.get("target", skill_name),
                                "detail": err.get("detail", ""),
                            }
                        )
                    if res.returncode != 0 and not vdata.get("errors"):
                        errors.append(
                            {
                                "gate": "validate",
                                "check": "harness-validate",
                                "target": skill_name,
                                "detail": f"harness-validate thoát mã {res.returncode}",
                            }
                        )
                except json.JSONDecodeError:
                    pass
            if not parsed_ok and res.returncode != 0:
                detail = (res.stderr or res.stdout or f"exit {res.returncode}").strip()
                errors.append(
                    {
                        "gate": "validate",
                        "check": "harness-validate",
                        "target": skill_name,
                        "detail": detail,
                    }
                )

    # Gate 2: Security red-team via bin/skill-redteam.py.
    redteam = _resolve_tool(root, "skill-redteam.py")
    if not redteam.is_file():
        errors.append(
            {
                "gate": "redteam",
                "check": "skill-redteam",
                "target": str(redteam),
                "detail": "không tìm thấy bin/skill-redteam.py",
            }
        )
    else:
        cmd = [sys.executable, str(redteam), "--fail-on", "high", "--json"]
        allow_file = root / "redteam-allow.txt"
        if allow_file.is_file():
            cmd.extend(["--allow-file", str(allow_file)])
        cmd.append(str(resolved_dir))
        res = subprocess.run(cmd, capture_output=True, text=True, env=_tool_env())
        parsed_ok = False
        high_seen = 0
        if res.stdout.strip():
            try:
                findings = json.loads(res.stdout)
                if isinstance(findings, list):
                    parsed_ok = True
                    for f in findings:
                        level = f.get("level", "")
                        entry = {
                            "gate": "redteam",
                            "check": f.get("rule", "redteam"),
                            "target": f"{f.get('file', skill_name)}:{f.get('line', 0)}",
                            "detail": f.get("detail", ""),
                        }
                        if level == "high":
                            high_seen += 1
                            errors.append(entry)
                        elif level == "medium":
                            warnings.append(entry)
            except json.JSONDecodeError:
                pass
        if res.returncode != 0 and (not parsed_ok or high_seen == 0):
            detail = (res.stderr or res.stdout or f"exit {res.returncode}").strip()
            errors.append(
                {
                    "gate": "redteam",
                    "check": "skill-redteam",
                    "target": skill_name,
                    "detail": detail,
                }
            )

    # Gate 3: Anti-bug verification gate for scripts/.
    scripts_dir = resolved_dir / "scripts"
    code_scripts: list[Path] = []
    if scripts_dir.is_dir():
        for p in sorted(scripts_dir.rglob("*")):
            rel = p.relative_to(resolved_dir)
            if _is_ignored(rel) or p.is_dir():
                continue
            if p.suffix.lower() in CODE_SCRIPT_EXTS:
                code_scripts.append(rel)

    has_scripts = bool(code_scripts)
    if has_scripts:
        artifact = _find_verification_artifact(resolved_dir, skill_name, root)
        if artifact is None:
            names_preview = ", ".join(p.as_posix() for p in code_scripts[:3])
            if len(code_scripts) > 3:
                names_preview += f", +{len(code_scripts) - 3}"
            finding = {
                "gate": "verify",
                "check": "untested-script",
                "target": f"{skill_name}/scripts",
                "detail": (
                    f"có {len(code_scripts)} script ({names_preview}) nhưng thiếu kiểm chứng "
                    f"(example*.md, tests/, test_*, *_test.*, fixtures/, test-{skill_name}.sh, "
                    "hoặc mục Test/Verify/Kiểm chứng/Smoke kèm code block trong SKILL.md)"
                ),
            }
            if allow_untested:
                warnings.append(finding)
            else:
                errors.append(finding)

    # Gate 4: NOTICE.md provenance reminder (warning only, non-blocking).
    notice_path = root / "skills" / "NOTICE.md"
    notice_found = False
    if notice_path.is_file():
        try:
            notice_text = notice_path.read_text(encoding="utf-8", errors="replace")
            notice_found = f"`{skill_name}`" in notice_text
        except OSError:
            notice_found = False
    if not notice_found:
        warnings.append(
            {
                "gate": "notice",
                "check": "missing-notice",
                "target": "skills/NOTICE.md",
                "detail": f"chưa có `{skill_name}` trong skills/NOTICE.md — nhớ bổ sung nguồn/giấy phép",
            }
        )

    return {
        "ok": not errors,
        "skill": skill_name,
        "errors": errors,
        "warnings": warnings,
        "has_scripts": has_scripts,
    }


def _update_sha256sums(skills_dir: Path, skill_name: str) -> bool:
    """Update <skills_dir>/SHA256SUMS for skill_name, keeping other entries intact and ASCII-sorted."""
    sums_path = skills_dir / "SHA256SUMS"
    prefix = f"{skill_name}/"
    entries: list[tuple[str, str]] = []

    if sums_path.is_file():
        for raw_line in sums_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line:
                continue
            m = SHA256_LINE_RE.match(line)
            if not m:
                continue
            digest, rel = m.group(1), m.group(2)
            if rel == "SHA256SUMS" or rel.startswith(prefix):
                continue
            entries.append((digest, rel))

    target_dir = skills_dir / skill_name
    if target_dir.is_dir():
        _, file_hashes = compute_tree_hashes(target_dir)
        for rel, digest in file_hashes.items():
            entries.append((digest, f"{skill_name}/{rel}"))

    entries.sort(key=lambda item: item[1].encode("utf-8"))
    content = "".join(f"{digest}  {rel}\n" for digest, rel in entries)

    tmp_fd, tmp_name = tempfile.mkstemp(prefix=".SHA256SUMS.", dir=str(skills_dir))
    try:
        with os.fdopen(tmp_fd, "w", encoding="utf-8") as fh:
            fh.write(content)
        os.replace(tmp_name, sums_path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise
    return True


def _create_snapshot(
    snapshot_root: Path,
    skill_name: str,
    source_dir: Path,
    *,
    action: str,
    reason: str,
    new_tree_sha256: str,
) -> tuple[str, str]:
    """Snapshot source_dir into <snapshot_root>/<skill_name>/<snapshot_id>/.

    Returns (snapshot_id, prev_tree_sha256).
    """
    prev_tree_sha256, prev_files = compute_tree_hashes(source_dir)
    now = datetime.now(timezone.utc)
    created_at = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    base_id = f"{now.strftime('%Y%m%dT%H%M%SZ')}-{prev_tree_sha256[:8]}"

    skill_snap_dir = snapshot_root / skill_name
    skill_snap_dir.mkdir(parents=True, exist_ok=True)

    snapshot_id = base_id
    suffix = 1
    while (skill_snap_dir / snapshot_id).exists():
        snapshot_id = f"{base_id}-{suffix}"
        suffix += 1

    snap_dir = skill_snap_dir / snapshot_id
    snap_dir.mkdir(parents=True, exist_ok=False)
    shutil.copytree(source_dir, snap_dir / "content", symlinks=True, ignore=_copy_ignore)

    manifest = {
        "schema_version": 1,
        "skill": skill_name,
        "snapshot_id": snapshot_id,
        "created_at": created_at,
        "reason": reason,
        "action": action,
        "prev_tree_sha256": prev_tree_sha256,
        "new_tree_sha256": new_tree_sha256,
        "files": prev_files,
    }
    (snap_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return snapshot_id, prev_tree_sha256


def _replace_skill_dir(source_dir: Path, target_dir: Path) -> None:
    """Cleanly replace target_dir with a copy of source_dir (safe for in-place promote)."""
    src_resolved = source_dir.resolve()
    tgt_resolved = target_dir.resolve()
    if src_resolved == tgt_resolved:
        return

    target_dir.parent.mkdir(parents=True, exist_ok=True)
    stage_parent = Path(tempfile.mkdtemp(prefix=f".promote-{target_dir.name}-", dir=str(target_dir.parent)))
    staged = stage_parent / target_dir.name
    try:
        shutil.copytree(src_resolved, staged, symlinks=True, ignore=_copy_ignore)
        if target_dir.exists():
            shutil.rmtree(target_dir)
        os.replace(staged, target_dir)
    finally:
        if stage_parent.exists():
            shutil.rmtree(stage_parent, ignore_errors=True)


def _snapshot_sort_key(snap: dict) -> tuple[str, str, int, str]:
    created_at = str(snap.get("created_at", ""))
    snap_id = str(snap.get("snapshot_id", ""))
    m = SNAP_ID_RE.match(snap_id)
    if m:
        ts_part = m.group(1)
        seq = int(m.group(2)) if m.group(2) else 0
    else:
        ts_part = ""
        seq = 0
    return (created_at, ts_part, seq, snap_id)


def _load_snapshots(snapshot_root: Path, skill_name: str | None = None) -> list[dict]:
    """Load snapshots under snapshot_root (all or one skill), sorted newest first."""
    if not snapshot_root.is_dir():
        return []

    if skill_name is not None:
        skill_dirs = [snapshot_root / skill_name] if (snapshot_root / skill_name).is_dir() else []
    else:
        skill_dirs = sorted(p for p in snapshot_root.iterdir() if p.is_dir() and not p.name.startswith("."))

    records: list[dict] = []
    for sdir in skill_dirs:
        for snap_dir in sdir.iterdir():
            if not snap_dir.is_dir() or snap_dir.name.startswith("."):
                continue
            manifest_path = snap_dir / "manifest.json"
            if not manifest_path.is_file():
                continue
            try:
                data = json.loads(manifest_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if not isinstance(data, dict):
                continue
            files = data.get("files") if isinstance(data.get("files"), dict) else {}
            records.append(
                {
                    "skill": data.get("skill", sdir.name),
                    "snapshot_id": data.get("snapshot_id", snap_dir.name),
                    "created_at": data.get("created_at", ""),
                    "action": data.get("action", ""),
                    "reason": data.get("reason", ""),
                    "prev_tree_sha256": data.get("prev_tree_sha256"),
                    "new_tree_sha256": data.get("new_tree_sha256"),
                    "file_count": len(files),
                    "_path": snap_dir,
                }
            )

    records.sort(key=_snapshot_sort_key, reverse=True)
    return records


def _public_snapshot(rec: dict) -> dict:
    return {k: v for k, v in rec.items() if not k.startswith("_")}


def _print_check_human(result: dict) -> None:
    for err in result["errors"]:
        print(f"FAIL [{err['gate']}:{err['check']}] {err['target']}: {err['detail']}")
    for warn in result["warnings"]:
        print(f"WARN [{warn['gate']}:{warn['check']}] {warn['target']}: {warn['detail']}")
    status = "OK" if result["ok"] else "FAIL"
    print(
        f"check: {status} · {result['skill']} "
        f"({len(result['errors'])} lỗi · {len(result['warnings'])} cảnh báo)"
    )


def cmd_check(args: argparse.Namespace) -> int:
    root = args.root.resolve()
    result = run_check(args.skill_dir, root, allow_untested=args.allow_untested)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        _print_check_human(result)
    return 0 if result["ok"] else 1


def cmd_promote(args: argparse.Namespace) -> int:
    root = args.root.resolve()
    snapshot_root = (args.snapshot_dir or (root / ".claude" / "skill-snapshots")).resolve()
    reason = args.reason.strip()
    if not reason:
        msg = "--reason không được để trống"
        if args.json:
            print(json.dumps({"ok": False, "error": msg}, ensure_ascii=False, indent=2))
        else:
            print(f"FAIL: {msg}", file=sys.stderr)
        return 1

    check_result = run_check(args.skill_dir, root, allow_untested=args.allow_untested)
    if not check_result["ok"]:
        if args.json:
            print(json.dumps(check_result, ensure_ascii=False, indent=2))
        else:
            _print_check_human(check_result)
        return 1

    skill_dir = args.skill_dir.resolve()
    skill_name = check_result["skill"]
    new_tree_sha256, new_files = compute_tree_hashes(skill_dir)

    skills_dir = root / "skills"
    target_dir = skills_dir / skill_name
    exists = target_dir.exists()
    action = "update" if exists else "create"
    prev_tree_sha256 = compute_tree_hashes(target_dir)[0] if exists else None

    if args.dry_run:
        payload = {
            "ok": True,
            "dry_run": True,
            "action": action,
            "skill": skill_name,
            "prev_tree_sha256": prev_tree_sha256,
            "new_tree_sha256": new_tree_sha256,
            "file_count": len(new_files),
            "warnings": check_result["warnings"],
        }
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            for warn in check_result["warnings"]:
                print(f"WARN [{warn['gate']}:{warn['check']}] {warn['target']}: {warn['detail']}")
            prev_short = prev_tree_sha256[:12] if prev_tree_sha256 else "none"
            print(
                f"promote (dry-run): {action} {skill_name} · {len(new_files)} files · "
                f"prev={prev_short} -> new={new_tree_sha256[:12]}"
            )
        return 0

    snapshot_id: str | None = None
    if exists:
        snapshot_id, prev_tree_sha256 = _create_snapshot(
            snapshot_root,
            skill_name,
            target_dir,
            action="promote",
            reason=reason,
            new_tree_sha256=new_tree_sha256,
        )

    skills_dir.mkdir(parents=True, exist_ok=True)
    _replace_skill_dir(skill_dir, target_dir)
    sha_updated = _update_sha256sums(skills_dir, skill_name)

    payload = {
        "ok": True,
        "action": action,
        "skill": skill_name,
        "snapshot_id": snapshot_id,
        "prev_tree_sha256": prev_tree_sha256,
        "new_tree_sha256": new_tree_sha256,
        "sha256sums_updated": sha_updated,
        "warnings": check_result["warnings"],
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for warn in check_result["warnings"]:
            print(f"WARN [{warn['gate']}:{warn['check']}] {warn['target']}: {warn['detail']}")
        snap_note = f" · snapshot={snapshot_id}" if snapshot_id else ""
        print(
            f"promote: OK ({action}) · {skill_name} · tree={new_tree_sha256[:12]}"
            f"{snap_note} · SHA256SUMS updated"
        )
    return 0


def cmd_history(args: argparse.Namespace) -> int:
    root = args.root.resolve()
    snapshot_root = (args.snapshot_dir or (root / ".claude" / "skill-snapshots")).resolve()

    if args.name is not None:
        name_err = _validate_skill_name(args.name)
        if name_err:
            if args.json:
                print(json.dumps({"snapshots": [], "error": name_err}, ensure_ascii=False, indent=2))
            else:
                print(f"FAIL: {name_err}", file=sys.stderr)
            return 1

    records = [_public_snapshot(r) for r in _load_snapshots(snapshot_root, args.name)]
    if args.json:
        print(json.dumps({"snapshots": records}, ensure_ascii=False, indent=2))
    else:
        if not records:
            scope = f" cho {args.name}" if args.name else ""
            print(f"history: chưa có snapshot nào{scope}")
        else:
            for rec in records:
                prev_short = (rec["prev_tree_sha256"] or "")[:8]
                print(
                    f"{rec['snapshot_id']}  {rec['skill']}  [{rec['action'] or 'promote'}]  "
                    f"{rec['created_at']}  tree={prev_short}  {rec['reason']}"
                )
    return 0


def cmd_rollback(args: argparse.Namespace) -> int:
    root = args.root.resolve()
    snapshot_root = (args.snapshot_dir or (root / ".claude" / "skill-snapshots")).resolve()
    skill_name = args.name

    name_err = _validate_skill_name(skill_name)
    if name_err:
        if args.json:
            print(json.dumps({"ok": False, "skill": skill_name, "error": name_err}, ensure_ascii=False, indent=2))
        else:
            print(f"FAIL: {name_err}", file=sys.stderr)
        return 1

    records = _load_snapshots(snapshot_root, skill_name)
    chosen: dict | None = None
    if args.to:
        for rec in records:
            if rec["snapshot_id"] == args.to:
                chosen = rec
                break
        if chosen is None:
            msg = f"không tìm thấy snapshot {args.to!r} cho skill {skill_name!r}"
            if args.json:
                print(json.dumps({"ok": False, "skill": skill_name, "error": msg}, ensure_ascii=False, indent=2))
            else:
                print(f"FAIL: {msg}", file=sys.stderr)
            return 1
    else:
        if not records:
            msg = f"chưa có snapshot nào cho skill {skill_name!r}"
            if args.json:
                print(json.dumps({"ok": False, "skill": skill_name, "error": msg}, ensure_ascii=False, indent=2))
            else:
                print(f"FAIL: {msg}", file=sys.stderr)
            return 1
        non_safety = [r for r in records if r.get("action") != "pre-rollback"]
        chosen = non_safety[0] if non_safety else records[0]

    snap_content = chosen["_path"] / "content"
    if not snap_content.is_dir():
        msg = f"snapshot {chosen['snapshot_id']!r} bị hỏng (thiếu thư mục content/)"
        if args.json:
            print(json.dumps({"ok": False, "skill": skill_name, "error": msg}, ensure_ascii=False, indent=2))
        else:
            print(f"FAIL: {msg}", file=sys.stderr)
        return 1

    restored_tree_sha256, _ = compute_tree_hashes(snap_content)

    if args.dry_run:
        payload = {
            "ok": True,
            "dry_run": True,
            "skill": skill_name,
            "target_snapshot_id": chosen["snapshot_id"],
            "target_created_at": chosen["created_at"],
            "target_reason": chosen["reason"],
            "target_tree_sha256": restored_tree_sha256,
        }
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(
                f"rollback (dry-run): {skill_name} -> {chosen['snapshot_id']} "
                f"(tree={restored_tree_sha256[:12]} · {chosen['reason']})"
            )
        return 0

    skills_dir = root / "skills"
    target_dir = skills_dir / skill_name
    safety_snapshot_id: str | None = None
    if target_dir.exists():
        safety_snapshot_id, _ = _create_snapshot(
            snapshot_root,
            skill_name,
            target_dir,
            action="pre-rollback",
            reason=f"pre-rollback -> {chosen['snapshot_id']}",
            new_tree_sha256=restored_tree_sha256,
        )

    skills_dir.mkdir(parents=True, exist_ok=True)
    _replace_skill_dir(snap_content, target_dir)
    restored_tree_sha256, _ = compute_tree_hashes(target_dir)
    sha_updated = _update_sha256sums(skills_dir, skill_name)

    payload = {
        "ok": True,
        "skill": skill_name,
        "restored_snapshot_id": chosen["snapshot_id"],
        "safety_snapshot_id": safety_snapshot_id,
        "restored_tree_sha256": restored_tree_sha256,
        "sha256sums_updated": sha_updated,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        safety_note = f" · safety={safety_snapshot_id}" if safety_snapshot_id else ""
        print(
            f"rollback: OK · {skill_name} -> {chosen['snapshot_id']} "
            f"(tree={restored_tree_sha256[:12]}){safety_note} · SHA256SUMS updated"
        )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="kiểm tra 4 cổng chất lượng & an toàn cho skill")
    p_check.add_argument("skill_dir", type=Path, help="thư mục skill cần kiểm tra")
    p_check.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="thư mục gốc repo")
    p_check.add_argument("--allow-untested", action="store_true", help="hạ lỗi untested-script xuống cảnh báo")
    p_check.add_argument("--json", action="store_true", help="in báo cáo JSON")
    p_check.set_defaults(func=cmd_check)

    p_promote = sub.add_parser("promote", help="kiểm tra, snapshot bản cũ (nếu có), promote vào skills/ và cập nhật SHA256SUMS")
    p_promote.add_argument("skill_dir", type=Path, help="thư mục skill nguồn")
    p_promote.add_argument("--reason", required=True, help="lý do promote (bắt buộc, không rỗng)")
    p_promote.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="thư mục gốc repo")
    p_promote.add_argument("--snapshot-dir", type=Path, default=None, help="thư mục lưu snapshot (mặc định <root>/.claude/skill-snapshots)")
    p_promote.add_argument("--allow-untested", action="store_true", help="hạ lỗi untested-script xuống cảnh báo")
    p_promote.add_argument("--dry-run", action="store_true", help="chỉ mô phỏng, không ghi file")
    p_promote.add_argument("--json", action="store_true", help="in báo cáo JSON")
    p_promote.set_defaults(func=cmd_promote)

    p_history = sub.add_parser("history", help="liệt kê lịch sử snapshot (mới nhất trước)")
    p_history.add_argument("name", nargs="?", default=None, help="tên skill (bỏ trống để xem tất cả)")
    p_history.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="thư mục gốc repo")
    p_history.add_argument("--snapshot-dir", type=Path, default=None, help="thư mục lưu snapshot")
    p_history.add_argument("--json", action="store_true", help="in báo cáo JSON")
    p_history.set_defaults(func=cmd_history)

    p_rollback = sub.add_parser("rollback", help="khôi phục skill về snapshot trước đó và cập nhật SHA256SUMS")
    p_rollback.add_argument("name", help="tên skill cần rollback")
    p_rollback.add_argument("--to", dest="to", default=None, help="snapshot_id đích (mặc định bản promote mới nhất)")
    p_rollback.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="thư mục gốc repo")
    p_rollback.add_argument("--snapshot-dir", type=Path, default=None, help="thư mục lưu snapshot")
    p_rollback.add_argument("--dry-run", action="store_true", help="chỉ mô phỏng, không ghi file")
    p_rollback.add_argument("--json", action="store_true", help="in báo cáo JSON")
    p_rollback.set_defaults(func=cmd_rollback)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
