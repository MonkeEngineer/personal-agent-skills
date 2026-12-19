#!/usr/bin/env python3
"""Validate, number, and list repository-local planning/ documents.

Uses only the Python 3 standard library.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import datetime
import pathlib
import re
import sys
from typing import Any


KEY_RE = re.compile(r"^[a-z][a-z0-9_]*$")
INT_RE = re.compile(r"^(?:0|[1-9][0-9]*)$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DOC_ID_RE = re.compile(r"^(T|D)-(0|[1-9][0-9]*)$")
FILENAME_RE = re.compile(r"^(\d+)-([a-z0-9]+(?:-[a-z0-9]+)*)\.md$")
FILENAME_NUM_RE = re.compile(r"^(\d+)-")

KIND_SPEC = {
    "task": {
        "folder": "tasks",
        "prefix": "T",
        "statuses": {"todo", "in-progress", "done", "cancelled"},
        "required_field": "goal",
        "required_heading": "## Goal",
    },
    "decision": {
        "folder": "decisions",
        "prefix": "D",
        "statuses": {"proposed", "accepted", "rejected", "superseded"},
        "required_field": "why",
        "required_heading": "## Why",
    },
}

FOLDER_TO_KIND = {spec["folder"]: kind for kind, spec in KIND_SPEC.items()}
SHARED_REQUIRED_FIELDS = ("id", "kind", "title", "status", "created", "updated")
FORBIDDEN_PLAIN_PREFIXES = ("|", ">", "{", "&", "*", "!", "?", "@", "`", "%")


@dataclass
class Document:
    path: pathlib.Path
    display_path: str
    folder_kind: str
    fields: dict[str, Any] = field(default_factory=dict)
    key_lines: dict[str, int] = field(default_factory=dict)
    body_lines: list[str] = field(default_factory=list)
    doc_id: str | None = None
    doc_num: int | None = None
    kind: str | None = None


def parse_quoted_string(text: str, start: int = 0) -> tuple[str | None, int, str | None]:
    """Parse a single- or double-quoted scalar starting at `start`."""
    quote = text[start]
    i = start + 1
    chars: list[str] = []
    n = len(text)

    if quote == "'":
        while i < n:
            ch = text[i]
            if ch == "'":
                if i + 1 < n and text[i + 1] == "'":
                    chars.append("'")
                    i += 2
                    continue
                return "".join(chars), i + 1, None
            chars.append(ch)
            i += 1
        return None, i, "unclosed single-quoted string (multi-line strings are not allowed)"

    while i < n:
        ch = text[i]
        if ch == "\\":
            if i + 1 >= n:
                return None, i, "dangling backslash in double-quoted string"
            nxt = text[i + 1]
            if nxt in ('"', "\\"):
                chars.append(nxt)
            else:
                return None, i, f"unsupported escape sequence '\\{nxt}' in double-quoted string"
            i += 2
            continue
        if ch == '"':
            return "".join(chars), i + 1, None
        chars.append(ch)
        i += 1
    return None, i, "unclosed double-quoted string (multi-line strings are not allowed)"


def parse_flow_list(val_str: str) -> tuple[list[Any] | None, str | None]:
    """Parse a single-line YAML flow list like `[T-1, D-2]` or `[]`."""
    if not val_str.endswith("]"):
        return None, "unclosed or multi-line flow list is not allowed"

    inner = val_str[1:-1].strip()
    if not inner:
        return [], None

    items: list[Any] = []
    i = 0
    n = len(inner)
    while i < n:
        while i < n and inner[i].isspace():
            i += 1
        if i >= n:
            return None, "trailing comma in flow list"

        ch = inner[i]
        if ch in ("[", "{"):
            return None, "nested collections inside a flow list are not allowed"
        if ch == ",":
            return None, "empty item in flow list"

        if ch in ('"', "'"):
            parsed, next_i, err = parse_quoted_string(inner, i)
            if err:
                return None, err
            items.append(parsed)
            i = next_i
            while i < n and inner[i].isspace():
                i += 1
            if i < n:
                if inner[i] != ",":
                    return None, "expected ',' between flow list items"
                i += 1
                if i >= n:
                    return None, "trailing comma in flow list"
            continue

        start = i
        while i < n and inner[i] != ",":
            if inner[i] in ("[", "]", "{", "}"):
                return None, "nested collections inside a flow list are not allowed"
            i += 1
        token = inner[start:i].strip()
        if not token:
            return None, "empty item in flow list"
        scalar, err = parse_plain_scalar(token)
        if err:
            return None, err
        items.append(scalar)
        if i < n and inner[i] == ",":
            i += 1
            if i >= n:
                return None, "trailing comma in flow list"

    return items, None


def parse_plain_scalar(val_str: str) -> tuple[Any, str | None]:
    """Parse an unquoted scalar (integer or plain string)."""
    if val_str in ("|", ">", "|-", ">-", "|+", ">+") or val_str.startswith(FORBIDDEN_PLAIN_PREFIXES):
        return None, f"unsupported YAML value syntax starting with {val_str[0]!r}"
    if val_str == "-" or val_str.startswith("- "):
        return None, "block list syntax is not allowed (use flow list [...])"
    if INT_RE.fullmatch(val_str):
        return int(val_str), None
    return val_str, None


def parse_value(val_str: str) -> tuple[Any, str | None]:
    """Parse a single restricted-YAML value."""
    if not val_str:
        return None, "missing value (use \"\" or [] for empty optional fields)"
    first = val_str[0]
    if first == "[":
        return parse_flow_list(val_str)
    if first in ('"', "'"):
        parsed, end_idx, err = parse_quoted_string(val_str, 0)
        if err:
            return None, err
        if val_str[end_idx:].strip():
            return None, "unexpected trailing characters after quoted string"
        return parsed, None
    return parse_plain_scalar(val_str)


def parse_frontmatter(
    path: pathlib.Path, display_path: str
) -> tuple[dict[str, Any], dict[str, int], list[str], list[str]]:
    """Parse restricted YAML frontmatter and return (fields, key_lines, body_lines, errors)."""
    errors: list[str] = []
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        return {}, {}, [], [f"{display_path}: cannot read file: {exc}"]

    lines = raw.splitlines()
    if not lines or lines[0] != "---":
        return {}, {}, lines, [f"{display_path}:1: missing opening frontmatter delimiter '---'"]

    closing_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx] == "---":
            closing_idx = idx
            break
    if closing_idx is None:
        return {}, {}, [], [f"{display_path}:1: missing closing frontmatter delimiter '---'"]

    fields: dict[str, Any] = {}
    key_lines: dict[str, int] = {}

    for idx in range(1, closing_idx):
        lineno = idx + 1
        line = lines[idx]
        if not line.strip():
            errors.append(f"{display_path}:{lineno}: blank line is not allowed in frontmatter")
            continue
        if line[0].isspace():
            errors.append(
                f"{display_path}:{lineno}: indented line (nested mapping or multi-line value) "
                "is not allowed in frontmatter"
            )
            continue
        if line.startswith("#"):
            errors.append(f"{display_path}:{lineno}: comments are not allowed in frontmatter")
            continue
        if ":" not in line:
            errors.append(f"{display_path}:{lineno}: expected 'key: value'")
            continue

        key, after_colon = line.split(":", 1)
        if not KEY_RE.fullmatch(key):
            errors.append(f"{display_path}:{lineno}: invalid frontmatter key {key!r}")
            continue
        if key in fields:
            errors.append(f"{display_path}:{lineno}: duplicate frontmatter key {key!r}")
            continue
        if not after_colon or not after_colon.strip():
            errors.append(
                f"{display_path}:{lineno}: missing value for key {key!r} "
                '(nested or multi-line values are not allowed; use "" or [] for empty optional fields)'
            )
            continue
        if not after_colon[0].isspace():
            errors.append(f"{display_path}:{lineno}: expected space after ':' for key {key!r}")
            continue

        value, err = parse_value(after_colon.strip())
        if err:
            errors.append(f"{display_path}:{lineno}: key {key!r}: {err}")
            continue
        fields[key] = value
        key_lines[key] = lineno

    body_lines = lines[closing_idx + 1 :]
    return fields, key_lines, body_lines, errors


def has_nonempty_section(body_lines: list[str], heading: str) -> bool:
    """Return True if `heading` exists and contains at least one non-heading content line."""
    in_section = False
    for line in body_lines:
        stripped = line.strip()
        if not in_section:
            if stripped == heading:
                in_section = True
            continue
        if stripped.startswith("## "):
            break
        if stripped and not stripped.startswith("#"):
            return True
    return False


def is_valid_iso_date(value: Any) -> bool:
    if not isinstance(value, str) or not DATE_RE.fullmatch(value):
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def format_rel_path(path: pathlib.Path, root: pathlib.Path) -> str:
    try:
        return str(path.relative_to(root.parent))
    except ValueError:
        return str(path)


def validate_readme(root: pathlib.Path) -> list[str]:
    readme = root / "README.md"
    display = format_rel_path(readme, root)
    if not readme.is_file():
        return [f"{display}: missing required planning/README.md"]

    fields, _, _, errors = parse_frontmatter(readme, display)
    if fields.get("format") != "planning":
        errors.append(f"{display}: frontmatter 'format' must be 'planning'")
    version = fields.get("format_version")
    if isinstance(version, bool) or version != 1:
        errors.append(f"{display}: frontmatter 'format_version' must be 1")
    spec = fields.get("spec")
    if not isinstance(spec, str) or not spec.strip():
        errors.append(f"{display}: frontmatter 'spec' must be a non-empty string")
    return errors


def validate_id_list(
    fields: dict[str, Any],
    field_name: str,
    expected_prefix: str,
    display: str,
    errors: list[str],
) -> list[str]:
    if field_name not in fields:
        return []
    raw = fields[field_name]
    if not isinstance(raw, list):
        errors.append(f"{display}: '{field_name}' must be a flow list of {expected_prefix}-<n> IDs")
        return []
    valid_ids: list[str] = []
    for item in raw:
        if not isinstance(item, str):
            errors.append(f"{display}: '{field_name}' entries must be strings, got {item!r}")
            continue
        match = DOC_ID_RE.fullmatch(item)
        if not match or match.group(1) != expected_prefix:
            errors.append(
                f"{display}: '{field_name}' entry {item!r} must be a {expected_prefix}-<n> ID"
            )
            continue
        valid_ids.append(item)
    return valid_ids


def load_documents(root: pathlib.Path) -> tuple[list[Document], list[str]]:
    docs: list[Document] = []
    errors: list[str] = []

    for folder_name, folder_kind in FOLDER_TO_KIND.items():
        folder = root / folder_name
        if not folder.exists():
            continue
        if not folder.is_dir():
            errors.append(f"{format_rel_path(folder, root)}: expected a directory")
            continue
        for md_path in sorted(folder.glob("*.md")):
            display = format_rel_path(md_path, root)
            fields, key_lines, body_lines, parse_errors = parse_frontmatter(md_path, display)
            errors.extend(parse_errors)
            doc = Document(
                path=md_path,
                display_path=display,
                folder_kind=folder_kind,
                fields=fields,
                key_lines=key_lines,
                body_lines=body_lines,
            )
            docs.append(doc)
    return docs, errors


def validate_document_structure(doc: Document) -> list[str]:
    errors: list[str] = []
    f = doc.fields
    display = doc.display_path

    for req in SHARED_REQUIRED_FIELDS:
        if req not in f or not isinstance(f[req], str) or not f[req].strip():
            errors.append(f"{display}: missing or empty required field '{req}'")

    for date_field in ("created", "updated"):
        if date_field in f and not is_valid_iso_date(f[date_field]):
            errors.append(f"{display}: '{date_field}' must be a valid ISO date YYYY-MM-DD")

    if "plan" in f and not isinstance(f["plan"], str):
        errors.append(f"{display}: 'plan' must be a string")

    kind = f.get("kind")
    if isinstance(kind, str) and kind in KIND_SPEC:
        doc.kind = kind
        if kind != doc.folder_kind:
            expected_folder = KIND_SPEC[kind]["folder"]
            errors.append(
                f"{display}: kind '{kind}' does not match folder '{KIND_SPEC[doc.folder_kind]['folder']}' "
                f"(expected '{expected_folder}/')"
            )
    elif "kind" in f:
        errors.append(
            f"{display}: unknown kind {kind!r} (expected one of: {', '.join(sorted(KIND_SPEC))})"
        )

    effective_kind = doc.kind or doc.folder_kind
    spec = KIND_SPEC[effective_kind]

    raw_id = f.get("id")
    if isinstance(raw_id, str) and raw_id.strip():
        id_match = DOC_ID_RE.fullmatch(raw_id)
        if not id_match or id_match.group(1) != spec["prefix"]:
            errors.append(
                f"{display}: invalid id {raw_id!r} for kind '{effective_kind}' "
                f"(expected '{spec['prefix']}-<n>')"
            )
        else:
            doc.doc_id = raw_id
            doc.doc_num = int(id_match.group(2))

    fname_match = FILENAME_RE.fullmatch(doc.path.name)
    if not fname_match:
        errors.append(
            f"{display}: file name must match '<NNNN>-<slug>.md' with lowercase kebab-case slug"
        )
    elif doc.doc_num is not None:
        expected_digits = f"{doc.doc_num:04d}"
        if fname_match.group(1) != expected_digits:
            errors.append(
                f"{display}: file name number '{fname_match.group(1)}' does not match id '{doc.doc_id}' "
                f"(expected prefix '{expected_digits}-')"
            )

    status = f.get("status")
    if isinstance(status, str) and status.strip():
        if status not in spec["statuses"]:
            allowed = ", ".join(sorted(spec["statuses"]))
            errors.append(
                f"{display}: unknown status {status!r} for kind '{effective_kind}' "
                f"(allowed: {allowed})"
            )

    req_field = spec["required_field"]
    if req_field not in f or not isinstance(f[req_field], str) or not f[req_field].strip():
        errors.append(f"{display}: missing or empty required field '{req_field}'")

    req_heading = spec["required_heading"]
    if not has_nonempty_section(doc.body_lines, req_heading):
        errors.append(f"{display}: missing or empty required body section '{req_heading}'")

    if effective_kind == "task":
        validate_id_list(f, "depends_on", "T", display, errors)
        validate_id_list(f, "implements", "D", display, errors)
        for opt_str in ("branch", "closed_by", "issue"):
            if opt_str in f and not isinstance(f[opt_str], str):
                errors.append(f"{display}: '{opt_str}' must be a string")
    else:
        validate_id_list(f, "supersedes", "D", display, errors)
        if "superseded_by" in f:
            sb = f["superseded_by"]
            if not isinstance(sb, str):
                errors.append(f"{display}: 'superseded_by' must be a decision ID string")
            elif sb:
                match = DOC_ID_RE.fullmatch(sb)
                if not match or match.group(1) != "D":
                    errors.append(f"{display}: 'superseded_by' value {sb!r} must be a D-<n> ID")
        if "branch" in f and f["branch"] != "":
            errors.append(f"{display}: decisions must not have a 'branch' field")

    return errors


def validate_links_and_uniqueness(docs: list[Document]) -> list[str]:
    errors: list[str] = []
    by_id: dict[str, list[Document]] = {}
    for doc in docs:
        if doc.doc_id:
            by_id.setdefault(doc.doc_id, []).append(doc)

    for doc_id, group in sorted(by_id.items()):
        if len(group) > 1:
            names = ", ".join(d.display_path for d in group)
            errors.append(f"duplicate ID {doc_id} in {names}")

    known_tasks = {doc_id for doc_id, group in by_id.items() if group[0].kind == "task"}
    known_decisions = {doc_id for doc_id, group in by_id.items() if group[0].kind == "decision"}

    for doc in docs:
        display = doc.display_path
        f = doc.fields
        if doc.kind == "task":
            deps = f.get("depends_on")
            if isinstance(deps, list):
                for dep in deps:
                    if isinstance(dep, str) and DOC_ID_RE.fullmatch(dep) and dep.startswith("T-"):
                        if dep == doc.doc_id:
                            errors.append(f"{display}: task cannot depend on itself ({dep})")
                        elif dep not in known_tasks:
                            errors.append(f"{display}: broken link in 'depends_on': {dep} not found")
            impls = f.get("implements")
            if isinstance(impls, list):
                for dec in impls:
                    if isinstance(dec, str) and DOC_ID_RE.fullmatch(dec) and dec.startswith("D-"):
                        if dec not in known_decisions:
                            errors.append(f"{display}: broken link in 'implements': {dec} not found")

        elif doc.kind == "decision":
            supersedes = f.get("supersedes")
            if isinstance(supersedes, list):
                for target_id in supersedes:
                    if (
                        isinstance(target_id, str)
                        and DOC_ID_RE.fullmatch(target_id)
                        and target_id.startswith("D-")
                    ):
                        if target_id == doc.doc_id:
                            errors.append(f"{display}: decision cannot supersede itself ({target_id})")
                        elif target_id not in known_decisions:
                            errors.append(
                                f"{display}: broken link in 'supersedes': {target_id} not found"
                            )
                        elif len(by_id[target_id]) == 1:
                            target_doc = by_id[target_id][0]
                            if target_doc.fields.get("status") != "superseded":
                                errors.append(
                                    f"{display}: 'supersedes' references {target_id}, "
                                    f"but {target_doc.display_path} does not have status 'superseded'"
                                )
                            if doc.doc_id and target_doc.fields.get("superseded_by") != doc.doc_id:
                                errors.append(
                                    f"{display}: 'supersedes' references {target_id}, "
                                    f"but {target_doc.display_path} does not set superseded_by: {doc.doc_id}"
                                )

            sb = f.get("superseded_by")
            status = f.get("status")
            if isinstance(sb, str) and sb:
                if status != "superseded":
                    errors.append(
                        f"{display}: 'superseded_by' is set to {sb}, so status must be 'superseded'"
                    )
                if DOC_ID_RE.fullmatch(sb) and sb.startswith("D-"):
                    if sb == doc.doc_id:
                        errors.append(f"{display}: decision cannot be superseded_by itself ({sb})")
                    elif sb not in known_decisions:
                        errors.append(f"{display}: broken link in 'superseded_by': {sb} not found")
                    elif len(by_id[sb]) == 1 and doc.doc_id:
                        target_doc = by_id[sb][0]
                        target_supersedes = target_doc.fields.get("supersedes")
                        if not isinstance(target_supersedes, list) or doc.doc_id not in target_supersedes:
                            errors.append(
                                f"{display}: 'superseded_by' points to {sb}, "
                                f"but {target_doc.display_path} does not list {doc.doc_id} in 'supersedes'"
                            )
            elif status == "superseded":
                errors.append(
                    f"{display}: status is 'superseded' but 'superseded_by' is missing or empty"
                )

    return errors


def cmd_validate(root: pathlib.Path) -> int:
    if not root.is_dir():
        print(f"{root}: planning directory not found", file=sys.stderr)
        return 1

    errors: list[str] = []
    errors.extend(validate_readme(root))
    docs, load_errors = load_documents(root)
    errors.extend(load_errors)
    for doc in docs:
        errors.extend(validate_document_structure(doc))
    errors.extend(validate_links_and_uniqueness(docs))

    for err in errors:
        print(err, file=sys.stderr)
    return 1 if errors else 0


def cmd_next_id(kind: str, root: pathlib.Path) -> int:
    spec = KIND_SPEC[kind]
    folder = root / spec["folder"]
    if not folder.is_dir():
        print(0)
        return 0

    max_num: int | None = None
    prefix = spec["prefix"]
    for md_path in sorted(folder.glob("*.md")):
        fname_match = FILENAME_NUM_RE.match(md_path.name)
        if fname_match:
            num = int(fname_match.group(1))
            max_num = num if max_num is None else max(max_num, num)

        fields, _, _, _ = parse_frontmatter(md_path, str(md_path))
        raw_id = fields.get("id")
        if isinstance(raw_id, str):
            id_match = DOC_ID_RE.fullmatch(raw_id)
            if id_match and id_match.group(1) == prefix:
                num = int(id_match.group(2))
                max_num = num if max_num is None else max(max_num, num)

    print(0 if max_num is None else max_num + 1)
    return 0


def format_doc_line(doc: Document, extra: str = "") -> str:
    doc_id = doc.doc_id or str(doc.fields.get("id", "?"))
    status = str(doc.fields.get("status", "?"))
    title = str(doc.fields.get("title", ""))
    summary_key = "goal" if doc.folder_kind == "task" else "why"
    summary = str(doc.fields.get(summary_key, ""))
    line = f"  {doc_id} [{status}] {title} — {summary}"
    if extra:
        line = f"{line} ({extra})"
    return line


def cmd_list(root: pathlib.Path, open_only: bool) -> int:
    if not root.is_dir():
        print(f"{root}: planning directory not found", file=sys.stderr)
        return 1

    docs, _ = load_documents(root)
    tasks: list[Document] = []
    decisions: list[Document] = []

    for doc in docs:
        raw_id = doc.fields.get("id")
        if isinstance(raw_id, str):
            match = DOC_ID_RE.fullmatch(raw_id)
            if match:
                doc.doc_id = raw_id
                doc.doc_num = int(match.group(2))
        kind = doc.fields.get("kind") or doc.folder_kind
        doc.kind = kind if isinstance(kind, str) else doc.folder_kind
        if doc.kind == "task":
            tasks.append(doc)
        elif doc.kind == "decision":
            decisions.append(doc)

    sort_key = lambda d: (d.doc_num if d.doc_num is not None else sys.maxsize, d.path.name)
    tasks.sort(key=sort_key)
    decisions.sort(key=sort_key)

    task_status_by_id = {
        d.doc_id: d.fields.get("status") for d in tasks if d.doc_id is not None
    }

    in_progress: list[Document] = []
    ready: list[Document] = []
    blocked: list[tuple[Document, list[str]]] = []
    closed_tasks: list[Document] = []

    for task in tasks:
        status = task.fields.get("status")
        if status == "in-progress":
            in_progress.append(task)
        elif status == "todo":
            deps = task.fields.get("depends_on")
            unmet = [
                dep
                for dep in (deps if isinstance(deps, list) else [])
                if task_status_by_id.get(dep) != "done"
            ]
            if unmet:
                blocked.append((task, unmet))
            else:
                ready.append(task)
        elif status in ("done", "cancelled"):
            closed_tasks.append(task)

    proposed = [d for d in decisions if d.fields.get("status") == "proposed"]
    accepted = [d for d in decisions if d.fields.get("status") == "accepted"]
    closed_decisions = [d for d in decisions if d.fields.get("status") in ("rejected", "superseded")]

    sections: list[tuple[str, list[str]]] = []
    if in_progress:
        sections.append(("In progress", [format_doc_line(d) for d in in_progress]))
    if ready:
        sections.append(("Ready", [format_doc_line(d) for d in ready]))
    if blocked:
        sections.append(
            (
                "Blocked",
                [format_doc_line(d, f"waiting on: {', '.join(unmet)}") for d, unmet in blocked],
            )
        )
    if not open_only and closed_tasks:
        sections.append(("Closed tasks", [format_doc_line(d) for d in closed_tasks]))
    if proposed:
        sections.append(("Proposed decisions", [format_doc_line(d) for d in proposed]))
    if accepted:
        sections.append(("Accepted decisions", [format_doc_line(d) for d in accepted]))
    if not open_only and closed_decisions:
        sections.append(("Closed decisions", [format_doc_line(d) for d in closed_decisions]))

    for idx, (header, lines) in enumerate(sections):
        if idx > 0:
            print()
        print(f"{header}:")
        for line in lines:
            print(line)

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="planning.py",
        description="Validate, number, and list repository-local planning/ documents.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_validate = sub.add_parser("validate", help="Validate all documents under a planning folder.")
    p_validate.add_argument(
        "root",
        nargs="?",
        default="./planning",
        help="Path to the planning folder (default: ./planning).",
    )

    p_next = sub.add_parser("next-id", help="Print the next numeric ID for a document kind.")
    p_next.add_argument("kind", choices=("task", "decision"), help="Document kind.")
    p_next.add_argument(
        "root",
        nargs="?",
        default="./planning",
        help="Path to the planning folder (default: ./planning).",
    )

    p_list = sub.add_parser("list", help="List planning documents grouped for picking next work.")
    p_list.add_argument(
        "root",
        nargs="?",
        default="./planning",
        help="Path to the planning folder (default: ./planning).",
    )
    p_list.add_argument(
        "--open",
        action="store_true",
        help="Hide done, cancelled, rejected, and superseded documents.",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = pathlib.Path(args.root)

    if args.command == "validate":
        return cmd_validate(root)
    if args.command == "next-id":
        return cmd_next_id(args.kind, root)
    if args.command == "list":
        return cmd_list(root, open_only=args.open)
    parser.error(f"unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
