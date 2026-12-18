#!/usr/bin/env python3
"""Deterministic, 0-token local verbatim memory preload from project self-docs/**/*.md
(canonical R20 files) + storage fidelity auditor.

Modes:
  1. Library (imported by bin/harness-events.py::m_knowledgelib):
     - find_matches(project_root, prompt, max_hits=2, max_chars=240, min_score=4.0)
     - format_preload_block(hits)
     - hook_preload(project_root, prompt, session_id="none")
  2. Hook mode (default when neither --prompt nor --check-fidelity is passed):
     Reads stdin JSON (`prompt`, `session_id`), uses --root or CLAUDE_PROJECT_DIR (default "."),
     prints preload block if matched, ALWAYS exits 0 (fail-open).
  3. CLI query mode:
     bin/memory-preload.py --root DIR --prompt "..." [--max N] [--max-chars N] [--json]
     Bypasses session cooldown for deterministic inspection.
  4. Storage fidelity audit mode:
     bin/memory-preload.py --check-fidelity [--root DIR] [--stale-days 180] [--strict] [--json]

Python 3 stdlib-only (no PyYAML). Never writes prompt text to state or logs.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True

EXCLUDE_BASENAMES = frozenset(
    {
        "MEMORY_INDEX.md",
        "00-START-HERE.md",
        "README.md",
        "document-map.md",
    }
)

DEFAULT_MAX_HITS = 2
DEFAULT_MAX_CHARS = 240
DEFAULT_STALE_DAYS = 180
MIN_LEN = 8
MIN_SCORE = 4.0
COOLDOWN = 3
MIN_BODY_FIDELITY_CHARS = 40
MAX_SESSIONS_IN_STATE = 20

FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", re.S)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TOKEN_RE = re.compile(r"[a-z0-9]+")

# Conservative function-word stopwords (folded, len >= 3) to avoid noisy overlap.
STOPWORDS = frozenset(
    {
        # English
        "the", "and", "for", "are", "but", "not", "you", "all", "can", "had",
        "her", "was", "one", "our", "out", "has", "have", "been", "from",
        "that", "this", "with", "they", "will", "what", "when", "where",
        "which", "who", "why", "how", "into", "onto", "than", "then", "them",
        "some", "such", "only", "also", "very", "just", "more", "most",
        "about", "after", "before", "does", "did", "doing", "would", "could",
        "should", "there", "their", "these", "those", "here", "your",
        # Vietnamese (folded)
        "cua", "cho", "voi", "nhung", "cac", "mot", "nhu", "khi", "neu", "thi",
        "nay", "kia", "day", "nhieu", "trong", "ngoai", "tren", "duoi", "giua",
        "duoc", "khong", "chua", "dang", "roi", "nua", "lam", "sao", "nao",
        "dau", "toi", "ban", "anh", "chi", "minh", "chung", "hay", "hoac",
        "tuy", "boi", "nen", "deu", "rat", "qua", "nhat", "tung", "moi",
        "the", "van", "cung", "con", "xem", "giup", "nhe", "nha", "gio",
        "hien", "tai", "cach",
    }
)


def _env_int(name: str, default: int, minimum: int = 1) -> int:
    raw = os.environ.get(name)
    if raw is None or not str(raw).strip():
        return default
    try:
        val = int(str(raw).strip())
        return val if val >= minimum else default
    except ValueError:
        return default


def _preload_disabled() -> bool:
    return (os.environ.get("HARNESS_MEMORY_PRELOAD") or "").strip().lower() in (
        "off",
        "0",
        "false",
    )


def fold(text: str) -> str:
    """Chữ thường, bỏ dấu tiếng Việt, đ -> d (khớp bin/skill-hint.py)."""
    text = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def _normalize_spaces(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _tokens(folded_text: str) -> set[str]:
    return {
        tok
        for tok in TOKEN_RE.findall(folded_text)
        if len(tok) >= 3 and tok not in STOPWORDS
    }


def _word_boundary_match(needle_folded: str, haystack_folded: str) -> bool:
    if not needle_folded:
        return False
    pattern = r"(?<![a-z0-9])" + re.escape(needle_folded) + r"(?![a-z0-9])"
    return re.search(pattern, haystack_folded) is not None


def _strip_inline_comment(raw: str) -> str:
    """Strip unquoted YAML `# comment` preceded by whitespace."""
    in_quote: str | None = None
    escape = False
    for idx, ch in enumerate(raw):
        if escape:
            escape = False
            continue
        if in_quote == '"' and ch == "\\":
            escape = True
            continue
        if in_quote:
            if ch == in_quote:
                in_quote = None
            continue
        if ch in ("'", '"'):
            in_quote = ch
        elif ch == "#" and (idx == 0 or raw[idx - 1].isspace()):
            return raw[:idx].rstrip()
    return raw.strip()


def _unquote(raw: str) -> str:
    s = raw.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        inner = s[1:-1]
        if s[0] == '"':
            inner = (
                inner.replace('\\"', '"')
                .replace("\\n", "\n")
                .replace("\\t", "\t")
                .replace("\\\\", "\\")
            )
        else:
            inner = inner.replace("''", "'")
        return inner.strip()
    return s


def _parse_inline_list(raw: str) -> list[str]:
    inner = raw.strip()
    if inner.startswith("[") and inner.endswith("]"):
        inner = inner[1:-1].strip()
    if not inner:
        return []
    items: list[str] = []
    buf: list[str] = []
    in_quote: str | None = None
    escape = False
    for ch in inner:
        if escape:
            buf.append(ch)
            escape = False
            continue
        if in_quote == '"' and ch == "\\":
            buf.append(ch)
            escape = True
            continue
        if in_quote:
            buf.append(ch)
            if ch == in_quote:
                in_quote = None
            continue
        if ch in ("'", '"'):
            in_quote = ch
            buf.append(ch)
        elif ch == ",":
            item = _unquote("".join(buf))
            if item:
                items.append(item)
            buf = []
        else:
            buf.append(ch)
    tail = _unquote("".join(buf))
    if tail:
        items.append(tail)
    return items


def parse_markdown_doc(text: str) -> tuple[bool, dict[str, object], str]:
    """Parse YAML frontmatter (stdlib-only) and return (has_frontmatter, meta, body)."""
    if text.startswith("\ufeff"):
        text = text[1:]
    match = FRONTMATTER_RE.match(text)
    if not match:
        return False, {}, text

    fm_raw = match.group(1)
    body = text[match.end() :]
    meta: dict[str, object] = {}

    lines = fm_raw.splitlines()
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        key_match = re.match(r"^([A-Za-z0-9_-]+)[ \t]*:[ \t]*(.*)$", line)
        if not key_match:
            i += 1
            continue

        key = key_match.group(1)
        val_raw = _strip_inline_comment(key_match.group(2))

        if val_raw in (">", "|", ">-", "|-"):
            fold_lines = val_raw.startswith(">")
            block_lines: list[str] = []
            i += 1
            while i < n:
                nxt = lines[i]
                if not nxt.strip():
                    block_lines.append("")
                    i += 1
                    continue
                if nxt.startswith((" ", "\t")):
                    block_lines.append(nxt.strip())
                    i += 1
                    continue
                break
            joined = (" ".join(x for x in block_lines if x) if fold_lines else "\n".join(block_lines)).strip()
            meta[key] = joined
            continue

        if val_raw.startswith("[") and val_raw.endswith("]"):
            meta[key] = _parse_inline_list(val_raw)
            i += 1
            continue

        if val_raw == "":
            # Possibly a YAML block list (`  - item`) or empty field.
            items: list[str] = []
            j = i + 1
            saw_list = False
            while j < n:
                nxt = lines[j]
                if not nxt.strip() or nxt.lstrip().startswith("#"):
                    j += 1
                    continue
                item_match = re.match(r"^[ \t]+-[ \t]+(.*)$", nxt)
                if item_match:
                    saw_list = True
                    item = _unquote(_strip_inline_comment(item_match.group(1)))
                    if item:
                        items.append(item)
                    j += 1
                    continue
                if re.match(r"^[ \t]+-[ \t]*$", nxt):
                    saw_list = True
                    j += 1
                    continue
                break
            if saw_list:
                meta[key] = items
                i = j
            else:
                meta[key] = [] if key == "aliases" else ""
                i += 1
            continue

        meta[key] = _unquote(val_raw)
        i += 1

    return True, meta, body


def _normalize_aliases(raw: object) -> list[str]:
    if isinstance(raw, list):
        return [str(x).strip() for x in raw if str(x).strip()]
    if isinstance(raw, str) and raw.strip():
        return [raw.strip()]
    return []


def extract_excerpt(body: str, max_chars: int = DEFAULT_MAX_CHARS) -> str:
    """Extract verbatim factual snippet from markdown body without rewriting."""
    cleaned = body.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not cleaned:
        return ""

    lines = [ln.rstrip() for ln in cleaned.split("\n")]
    # Drop a single leading H1 heading if there is body content beneath it.
    if lines and re.match(r"^#\s+\S", lines[0]):
        rest_lines = lines[1:]
        while rest_lines and not rest_lines[0].strip():
            rest_lines.pop(0)
        if rest_lines:
            lines = rest_lines

    text = "\n".join(lines).strip()
    text = re.sub(r"\n{3,}", "\n\n", text)

    if max_chars <= 0:
        return ""
    if len(text) <= max_chars:
        return text
    if max_chars == 1:
        return "…"

    limit = max_chars - 1
    cut = text[:limit]
    # Prefer a clean word/line boundary in the latter portion so we don't chop mid-word.
    min_boundary = int(limit * 0.6)
    last_ws = max(cut.rfind(" "), cut.rfind("\n"), cut.rfind("\t"))
    if last_ws >= min_boundary:
        cut = cut[:last_ws]
    return cut.rstrip() + "…"


def discover_docs(project_root: str | Path) -> list[dict[str, object]]:
    """Scan <root>/self-docs/**/*.md excluding canonical index basenames."""
    root = Path(project_root)
    self_docs = root / "self-docs"
    if not self_docs.is_dir():
        return []

    files: list[tuple[str, Path]] = []
    for path in self_docs.rglob("*.md"):
        if not path.is_file() or path.name in EXCLUDE_BASENAMES:
            continue
        try:
            rel_path = path.relative_to(root).as_posix()
        except ValueError:
            rel_path = path.as_posix()
        files.append((rel_path, path))

    files.sort(key=lambda item: item[0])
    docs: list[dict[str, object]] = []
    for rel_path, path in files:
        try:
            raw = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        has_fm, meta, body = parse_markdown_doc(raw)
        docs.append(
            {
                "path": path,
                "rel_path": rel_path,
                "has_frontmatter": has_fm,
                "meta": meta,
                "body": body,
            }
        )
    return docs


def _score_docs(
    project_root: str | Path,
    prompt: str,
    max_chars: int,
    min_score: float,
) -> list[dict[str, object]]:
    """Score self-docs for prompt; require a word-boundary match on alias or id.

    Token overlap with canonical_question, domain, entity_type, and body is used
    only for ranking among docs that already matched an alias or id.
    """
    prompt_stripped = (prompt or "").strip()
    if len(prompt_stripped) < MIN_LEN or prompt_stripped.startswith("/"):
        return []

    prompt_folded = _normalize_spaces(fold(prompt_stripped))
    prompt_tokens = _tokens(prompt_folded)

    hits: list[dict[str, object]] = []
    for doc in discover_docs(project_root):
        body = str(doc["body"])
        if not body.strip():
            continue

        meta = doc["meta"] if isinstance(doc["meta"], dict) else {}
        rel_path = str(doc["rel_path"])
        doc_id = str(meta.get("id") or "").strip()
        canonical_question = str(meta.get("canonical_question") or "").strip()
        aliases = _normalize_aliases(meta.get("aliases"))
        entity_type = str(meta.get("entity_type") or "").strip()
        domain = str(meta.get("domain") or "").strip()
        last_verified = str(meta.get("last_verified") or "").strip()

        score = 0.0
        matched_aliases: list[str] = []

        # 1. Exact word-boundary phrase match on unique aliases (len >= 3): +6 each.
        seen_aliases: set[str] = set()
        for alias in aliases:
            af = _normalize_spaces(fold(alias))
            if len(af) < 3 or af in seen_aliases:
                continue
            seen_aliases.add(af)
            if _word_boundary_match(af, prompt_folded):
                score += 6.0
                matched_aliases.append(alias)

        # 2. Word-boundary match on id (and with -/_ normalized to spaces): +5 once.
        id_matched = False
        if doc_id:
            id_raw = _normalize_spaces(fold(doc_id))
            id_norm = _normalize_spaces(re.sub(r"[-_]+", " ", id_raw))
            id_candidates = []
            for cand in (id_raw, id_norm):
                if len(cand) >= 3 and cand not in id_candidates:
                    id_candidates.append(cand)
            if any(_word_boundary_match(cand, prompt_folded) for cand in id_candidates):
                score += 5.0
                id_matched = True

        # Require at least one word-boundary phrase match on alias or id;
        # token overlap below only ranks already-matched documents.
        if not matched_aliases and not id_matched:
            continue

        # 3. Token overlap with canonical_question + aliases: +2 per matched token.
        if prompt_tokens:
            qa_source = " ".join([canonical_question] + aliases)
            qa_tokens = _tokens(fold(qa_source))
            score += 2.0 * len(prompt_tokens & qa_tokens)

            # 4. Token overlap with domain / entity_type: +1.5 per matched token.
            de_tokens = _tokens(fold(f"{domain} {entity_type}"))
            score += 1.5 * len(prompt_tokens & de_tokens)

            # 5. Token overlap with body (first 1500 chars): +0.5 per token, capped at +3.0.
            body_tokens = _tokens(fold(body[:1500]))
            score += min(3.0, 0.5 * len(prompt_tokens & body_tokens))

        if score >= min_score:
            hits.append(
                {
                    "id": doc_id or rel_path,
                    "rel_path": rel_path,
                    "canonical_question": canonical_question,
                    "entity_type": entity_type,
                    "domain": domain,
                    "last_verified": last_verified,
                    "score": round(score, 2),
                    "matched_aliases": matched_aliases,
                    "excerpt": extract_excerpt(body, max_chars=max_chars),
                }
            )

    hits.sort(key=lambda item: (-float(item["score"]), str(item["rel_path"])))
    return hits


def find_matches(
    project_root: str | Path,
    prompt: str,
    max_hits: int | None = None,
    max_chars: int | None = None,
    min_score: float = MIN_SCORE,
) -> list[dict[str, object]]:
    """Find top matching self-docs for prompt (deterministic, no cooldown)."""
    limit_hits = (
        max_hits
        if max_hits is not None
        else _env_int("HARNESS_MEMORY_PRELOAD_MAX", DEFAULT_MAX_HITS)
    )
    limit_chars = (
        max_chars
        if max_chars is not None
        else _env_int("HARNESS_MEMORY_PRELOAD_CHARS", DEFAULT_MAX_CHARS)
    )
    if limit_hits <= 0:
        return []
    hits = _score_docs(project_root, prompt, max_chars=limit_chars, min_score=min_score)
    return hits[:limit_hits]


def format_preload_block(hits: list[dict[str, object]]) -> str:
    """Format matched docs into a compact verbatim preload block."""
    if not hits:
        return ""
    lines = [
        "[harness R19 memory-preload] Tri thức cục bộ khớp câu hỏi (verbatim từ self-docs/, 0 MCP round-trip):"
    ]
    for hit in hits:
        doc_id = str(hit.get("id") or hit.get("rel_path") or "unknown")
        rel_path = str(hit.get("rel_path") or "")
        verified = str(hit.get("last_verified") or "unknown")
        excerpt = str(hit.get("excerpt") or "").strip()
        lines.append(f"- {doc_id} ({rel_path}, last_verified: {verified})")
        if excerpt:
            indented = "\n".join(f"  {ln}" if ln else "" for ln in excerpt.splitlines())
            lines.append(indented)
    lines.append(
        "Đối chiếu lại với mã nguồn hiện tại trước khi khẳng định; đọc đầy đủ file nếu cần ngữ cảnh rộng hơn."
    )
    return "\n".join(lines)


def _state_path(project_root: str | Path) -> Path:
    override = os.environ.get("MEMORY_PRELOAD_STATE")
    if override:
        return Path(override)
    return Path(project_root) / ".claude" / "audit" / ".memory-preload-state.json"


def _load_state(path: Path) -> dict[str, dict[str, object]]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except Exception:
        return {}


def _save_state(path: Path, state: dict[str, dict[str, object]]) -> None:
    try:
        if len(state) > MAX_SESSIONS_IN_STATE:
            ordered = sorted(state, key=lambda k: int((state[k] or {}).get("n", 0)))
            for k in ordered[: len(state) - MAX_SESSIONS_IN_STATE]:
                del state[k]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def hook_preload(project_root: str | Path, prompt: str, session_id: str = "none") -> str:
    """UserPromptSubmit entry point: env gate + cooldown + fail-open. Never logs prompt text."""
    try:
        if _preload_disabled():
            return ""
        prompt_stripped = (prompt or "").strip()
        if len(prompt_stripped) < MIN_LEN or prompt_stripped.startswith("/"):
            return ""

        root = Path(project_root)
        if not (root / "self-docs").is_dir():
            return ""

        max_hits = _env_int("HARNESS_MEMORY_PRELOAD_MAX", DEFAULT_MAX_HITS)
        max_chars = _env_int("HARNESS_MEMORY_PRELOAD_CHARS", DEFAULT_MAX_CHARS)
        candidates = _score_docs(root, prompt_stripped, max_chars=max_chars, min_score=MIN_SCORE)

        sp = _state_path(root)
        sid = str(session_id or "none")
        state = _load_state(sp)

        if not candidates:
            # Advance turn counter if this session is already tracked so cooldown expires naturally.
            if sid in state and isinstance(state[sid], dict):
                sess = state[sid]
                sess["n"] = int(sess.get("n", 0)) + 1
                _save_state(sp, state)
            return ""

        sess = state.get(sid)
        if not isinstance(sess, dict):
            sess = {"n": 0, "last": {}}
        last = sess.get("last")
        if not isinstance(last, dict):
            last = {}
        sess["n"] = int(sess.get("n", 0)) + 1
        turn = sess["n"]

        selected: list[dict[str, object]] = []
        for hit in candidates:
            doc_id = str(hit["id"])
            prev_turn = int(last.get(doc_id, -99))
            if turn - prev_turn <= COOLDOWN:
                continue
            selected.append(hit)
            last[doc_id] = turn
            if len(selected) >= max_hits:
                break

        sess["last"] = last
        state[sid] = sess
        _save_state(sp, state)

        return format_preload_block(selected)
    except Exception:
        return ""


def _body_fidelity_text(body: str) -> str:
    """Strip markdown headings, markdown links, raw URLs, and collapse whitespace."""
    text = body.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"(?m)^\s*#+\s.*$", "", text)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def check_fidelity(
    project_root: str | Path,
    stale_days: int = DEFAULT_STALE_DAYS,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Audit canonical self-docs/**/*.md for storage fidelity issues."""
    root = Path(project_root)
    ref_day = today or datetime.date.today()
    docs = discover_docs(root)
    issues: list[dict[str, str]] = []

    for doc in docs:
        rel_path = str(doc["rel_path"])
        has_fm = bool(doc["has_frontmatter"])
        meta = doc["meta"] if isinstance(doc["meta"], dict) else {}
        body = str(doc["body"])

        if not has_fm:
            issues.append(
                {
                    "file": rel_path,
                    "code": "missing-frontmatter",
                    "detail": "thiếu YAML frontmatter (--- ... ---)",
                }
            )
        else:
            aliases = _normalize_aliases(meta.get("aliases"))
            if not aliases:
                issues.append(
                    {
                        "file": rel_path,
                        "code": "missing-aliases",
                        "detail": "thiếu hoặc rỗng `aliases` (giảm recall khi memory-preload)",
                    }
                )

            raw_date = str(meta.get("last_verified") or "").strip()
            parsed_date: datetime.date | None = None
            if not raw_date or not DATE_RE.match(raw_date):
                issues.append(
                    {
                        "file": rel_path,
                        "code": "missing-or-invalid-date",
                        "detail": f"`last_verified` thiếu hoặc sai định dạng YYYY-MM-DD ({raw_date!r})",
                    }
                )
            else:
                try:
                    parsed_date = datetime.date.fromisoformat(raw_date)
                except ValueError:
                    issues.append(
                        {
                            "file": rel_path,
                            "code": "missing-or-invalid-date",
                            "detail": f"`last_verified` không phải ngày hợp lệ ({raw_date!r})",
                        }
                    )

            if parsed_date is not None:
                age_days = (ref_day - parsed_date).days
                if age_days > stale_days:
                    issues.append(
                        {
                            "file": rel_path,
                            "code": "stale-doc",
                            "detail": f"`last_verified`={raw_date} đã cũ {age_days} ngày (> {stale_days})",
                        }
                    )

        clean_body = _body_fidelity_text(body)
        if len(clean_body) < MIN_BODY_FIDELITY_CHARS:
            issues.append(
                {
                    "file": rel_path,
                    "code": "short-body",
                    "detail": (
                        f"nội dung body sau khi bỏ heading/link chỉ còn {len(clean_body)} ký tự "
                        f"(< {MIN_BODY_FIDELITY_CHARS})"
                    ),
                }
            )

    return {
        "root": str(root),
        "checked": len(docs),
        "issues": issues,
    }


def _run_hook_mode(project_root: Path) -> int:
    try:
        raw = sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
        if not isinstance(data, dict):
            return 0
        prompt = str(data.get("prompt") or "")
        sid = str(data.get("session_id") or "none")
        block = hook_preload(project_root, prompt, session_id=sid)
        if block:
            print(block)
    except Exception:
        pass
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic 0-token verbatim memory preload & fidelity auditor for self-docs/."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Thư mục gốc dự án (mặc định: CLAUDE_PROJECT_DIR hoặc '.')",
    )
    parser.add_argument(
        "--prompt",
        type=str,
        default=None,
        help="Chế độ CLI query: truy vấn trực tiếp self-docs/ (bỏ qua cooldown phiên)",
    )
    parser.add_argument(
        "--max",
        dest="max_hits",
        type=int,
        default=None,
        help=f"Số kết quả tối đa (mặc định: HARNESS_MEMORY_PRELOAD_MAX hoặc {DEFAULT_MAX_HITS})",
    )
    parser.add_argument(
        "--max-chars",
        dest="max_chars",
        type=int,
        default=None,
        help=f"Độ dài tối đa mỗi trích đoạn verbatim (mặc định: HARNESS_MEMORY_PRELOAD_CHARS hoặc {DEFAULT_MAX_CHARS})",
    )
    parser.add_argument(
        "--min-score",
        type=float,
        default=MIN_SCORE,
        help=f"Ngưỡng điểm tối thiểu (mặc định: {MIN_SCORE})",
    )
    parser.add_argument(
        "--check-fidelity",
        action="store_true",
        help="Kiểm tra chất lượng lưu trữ (storage fidelity) của self-docs/**/*.md",
    )
    parser.add_argument(
        "--stale-days",
        type=int,
        default=DEFAULT_STALE_DAYS,
        help=f"Số ngày trước khi coi last_verified là cũ (mặc định: {DEFAULT_STALE_DAYS})",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Với --check-fidelity: trả exit 1 nếu có bất kỳ vấn đề nào",
    )
    parser.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        help="Xuất kết quả JSON (cho --prompt hoặc --check-fidelity)",
    )
    args = parser.parse_args(argv)

    project_root = (
        args.root if args.root is not None else Path(os.environ.get("CLAUDE_PROJECT_DIR") or ".")
    )

    if args.check_fidelity:
        report = check_fidelity(project_root, stale_days=args.stale_days)
        if args.as_json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            issues = report["issues"]
            checked = report["checked"]
            if issues:
                for item in issues:
                    print(f"[{item['code']}] {item['file']}: {item['detail']}")
                print(f"fidelity: {len(issues)} issue(s) across {checked} file(s)")
            else:
                print(f"fidelity: OK (0 issues across {checked} file(s))")
        return 1 if (args.strict and report["issues"]) else 0

    if args.prompt is not None:
        hits = find_matches(
            project_root,
            args.prompt,
            max_hits=args.max_hits,
            max_chars=args.max_chars,
            min_score=args.min_score,
        )
        if args.as_json:
            payload = {
                "root": str(project_root),
                "prompt_len": len(args.prompt),
                "hits": hits,
            }
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            block = format_preload_block(hits)
            if block:
                print(block)
        return 0

    return _run_hook_mode(project_root)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        raise SystemExit(0)
