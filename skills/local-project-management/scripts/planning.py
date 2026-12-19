#!/usr/bin/env python3
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import datetime
import os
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
    body_lines: list[str] = field(default_factory=list)
    doc_id: str | None = None
    doc_num: int | None = None
    kind: str | None = None


def parse_doc_id(value: Any, expected_prefix: str | None = None) -> int | None:
    if not isinstance(value, str):
        return None
    match = DOC_ID_RE.fullmatch(value)
    if not match:
        return None
    if expected_prefix is not None and match.group(1) != expected_prefix:
        return None
    return int(match.group(2))


def parse_quoted_string(text: str, start: int = 0) -> tuple[str | None, int, str | None]:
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
            parsed, i, err = parse_quoted_string(inner, i)
            if err:
                return None, err
            items.append(parsed)
        else:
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

        while i < n and inner[i].isspace():
            i += 1
        if i < n:
            if inner[i] != ",":
                return None, "expected ',' between flow list items"
            i += 1
            if i >= n:
                return None, "trailing comma in flow list"

    return items, None


def parse_plain_scalar(val_str: str) -> tuple[Any, str | None]:
    if val_str in ("|", ">", "|-", ">-", "|+", ">+") or val_str.startswith(FORBIDDEN_PLAIN_PREFIXES):
        return None, f"unsupported YAML value syntax starting with {val_str[0]!r}"
    if val_str == "-" or val_str.startswith("- "):
        return None, "block list syntax is not allowed (use flow list [...])"
    if INT_RE.fullmatch(val_str):
        return int(val_str), None
    return val_str, None


def parse_value(val_str: str) -> tuple[Any, str | None]:
    if not val_str:
        return None, 'missing value (use "" or [] for empty optional fields)'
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


def parse_frontmatter_stream(
    fh: Any, display_path: str, *, include_body: bool = True
) -> tuple[dict[str, Any], list[str], list[str]]:
    errors: list[str] = []
    fm_lines: list[str] = []
    body_lines: list[str] = []

    first_raw = fh.readline()
    if not first_raw or first_raw.rstrip("\r\n") != "---":
        return {}, [], [f"{display_path}:1: missing opening frontmatter delimiter '---'"]

    closed = False
    for raw_line in fh:
        line = raw_line.rstrip("\r\n")
        if line == "---":
            closed = True
            break
        fm_lines.append(line)

    if not closed:
        return {}, [], [f"{display_path}:1: missing closing frontmatter delimiter '---'"]

    if include_body:
        body_lines = [raw_line.rstrip("\r\n") for raw_line in fh]

    fields: dict[str, Any] = {}
    for idx, line in enumerate(fm_lines):
        lineno = idx + 2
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

    return fields, body_lines, errors


def parse_frontmatter(
    path: pathlib.Path, display_path: str, *, include_body: bool = True
) -> tuple[dict[str, Any], list[str], list[str]]:
    try:
        with path.open(encoding="utf-8") as fh:
            return parse_frontmatter_stream(fh, display_path, include_body=include_body)
    except OSError as exc:
        return {}, [], [f"{display_path}: cannot read file: {exc}"]


def read_frontmatter_id(path: pathlib.Path, expected_prefix: str) -> int | None:
    try:
        with path.open(encoding="utf-8") as fh:
            if fh.readline().rstrip("\r\n") != "---":
                return None
            for raw_line in fh:
                line = raw_line.rstrip("\r\n")
                if line == "---":
                    return None
                if line.startswith("id:"):
                    val, err = parse_value(line[3:].strip())
                    if err:
                        return None
                    return parse_doc_id(val, expected_prefix)
    except OSError:
        return None
    return None


def has_nonempty_section(body_lines: list[str], heading: str) -> bool:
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
    try:
        with readme.open(encoding="utf-8") as fh:
            fields, _, errors = parse_frontmatter_stream(fh, display, include_body=False)
    except (FileNotFoundError, IsADirectoryError):
        return [f"{display}: missing required planning/README.md"]
    except OSError as exc:
        return [f"{display}: cannot read file: {exc}"]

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
) -> None:
    if field_name not in fields:
        return
    raw = fields[field_name]
    if not isinstance(raw, list):
        errors.append(f"{display}: '{field_name}' must be a flow list of {expected_prefix}-<n> IDs")
        return
    for item in raw:
        if not isinstance(item, str):
            errors.append(f"{display}: '{field_name}' entries must be strings, got {item!r}")
        elif parse_doc_id(item, expected_prefix) is None:
            errors.append(
                f"{display}: '{field_name}' entry {item!r} must be a {expected_prefix}-<n> ID"
            )


def load_documents(
    root: pathlib.Path, *, include_body: bool = True
) -> tuple[list[Document], list[str]]:
    docs: list[Document] = []
    errors: list[str] = []

    for folder_name, folder_kind in FOLDER_TO_KIND.items():
        folder = root / folder_name
        try:
            with os.scandir(folder) as entries:
                md_paths = sorted(
                    pathlib.Path(entry.path)
                    for entry in entries
                    if entry.name.endswith(".md") and entry.is_file()
                )
        except FileNotFoundError:
            continue
        except NotADirectoryError:
            errors.append(f"{format_rel_path(folder, root)}: expected a directory")
            continue

        for md_path in md_paths:
            display = format_rel_path(md_path, root)
            fields, body_lines, parse_errors = parse_frontmatter(
                md_path, display, include_body=include_body
            )
            errors.extend(parse_errors)
            docs.append(
                Document(
                    path=md_path,
                    display_path=display,
                    folder_kind=folder_kind,
                    fields=fields,
                    body_lines=body_lines,
                )
            )
    return docs, errors


def check_required_string(
    fields: dict[str, Any], field_name: str, display: str, errors: list[str]
) -> None:
    val = fields.get(field_name)
    if not isinstance(val, str) or not val.strip():
        errors.append(f"{display}: missing or empty required field '{field_name}'")


def validate_document_structure(doc: Document) -> list[str]:
    errors: list[str] = []
    f = doc.fields
    display = doc.display_path

    for req in SHARED_REQUIRED_FIELDS:
        check_required_string(f, req, display, errors)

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
        id_num = parse_doc_id(raw_id, spec["prefix"])
        if id_num is None:
            errors.append(
                f"{display}: invalid id {raw_id!r} for kind '{effective_kind}' "
                f"(expected '{spec['prefix']}-<n>')"
            )
        else:
            doc.doc_id = raw_id
            doc.doc_num = id_num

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
    if isinstance(status, str) and status.strip() and status not in spec["statuses"]:
        allowed = ", ".join(sorted(spec["statuses"]))
        errors.append(
            f"{display}: unknown status {status!r} for kind '{effective_kind}' "
            f"(allowed: {allowed})"
        )

    check_required_string(f, spec["required_field"], display, errors)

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
            elif sb and parse_doc_id(sb, "D") is None:
                errors.append(f"{display}: 'superseded_by' value {sb!r} must be a D-<n> ID")
        if "branch" in f and f["branch"] != "":
            errors.append(f"{display}: decisions must not have a 'branch' field")

    return errors


def _check_link_targets(
    doc: Document,
    field_name: str,
    prefix: str,
    known_ids: set[str],
    errors: list[str],
    *,
    self_error: str | None = None,
) -> list[str]:
    raw = doc.fields.get(field_name)
    if not isinstance(raw, list):
        return []
    resolved: list[str] = []
    for target in raw:
        if parse_doc_id(target, prefix) is None:
            continue
        if self_error and target == doc.doc_id:
            errors.append(f"{doc.display_path}: {self_error} ({target})")
        elif target not in known_ids:
            errors.append(f"{doc.display_path}: broken link in '{field_name}': {target} not found")
        else:
            resolved.append(target)
    return resolved


def _validate_task_links(
    doc: Document, known_tasks: set[str], known_decisions: set[str], errors: list[str]
) -> None:
    _check_link_targets(
        doc, "depends_on", "T", known_tasks, errors, self_error="task cannot depend on itself"
    )
    _check_link_targets(doc, "implements", "D", known_decisions, errors)


def _validate_decision_links(
    doc: Document,
    by_id: dict[str, list[Document]],
    known_decisions: set[str],
    errors: list[str],
) -> None:
    display = doc.display_path
    resolved_supersedes = _check_link_targets(
        doc,
        "supersedes",
        "D",
        known_decisions,
        errors,
        self_error="decision cannot supersede itself",
    )
    for target_id in resolved_supersedes:
        if len(by_id[target_id]) != 1:
            continue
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

    sb = doc.fields.get("superseded_by")
    status = doc.fields.get("status")
    if not (isinstance(sb, str) and sb):
        if status == "superseded":
            errors.append(
                f"{display}: status is 'superseded' but 'superseded_by' is missing or empty"
            )
        return

    if status != "superseded":
        errors.append(
            f"{display}: 'superseded_by' is set to {sb}, so status must be 'superseded'"
        )
    if parse_doc_id(sb, "D") is None:
        return
    if sb == doc.doc_id:
        errors.append(f"{display}: decision cannot be superseded_by itself ({sb})")
        return
    if sb not in known_decisions:
        errors.append(f"{display}: broken link in 'superseded_by': {sb} not found")
        return
    if len(by_id[sb]) == 1 and doc.doc_id:
        target_doc = by_id[sb][0]
        target_supersedes = target_doc.fields.get("supersedes")
        if not isinstance(target_supersedes, list) or doc.doc_id not in target_supersedes:
            errors.append(
                f"{display}: 'superseded_by' points to {sb}, "
                f"but {target_doc.display_path} does not list {doc.doc_id} in 'supersedes'"
            )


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
        if doc.kind == "task":
            _validate_task_links(doc, known_tasks, known_decisions, errors)
        elif doc.kind == "decision":
            _validate_decision_links(doc, by_id, known_decisions, errors)

    return errors


def cmd_validate(root: pathlib.Path) -> int:
    if not root.is_dir():
        print(f"{root}: planning directory not found", file=sys.stderr)
        return 1

    errors: list[str] = []
    errors.extend(validate_readme(root))
    docs, load_errors = load_documents(root, include_body=True)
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
    prefix = spec["prefix"]
    max_num: int | None = None

    try:
        with os.scandir(folder) as entries:
            for entry in entries:
                if not entry.name.endswith(".md") or not entry.is_file():
                    continue
                fname_match = FILENAME_NUM_RE.match(entry.name)
                if fname_match:
                    num = int(fname_match.group(1))
                    max_num = num if max_num is None else max(max_num, num)
                id_num = read_frontmatter_id(pathlib.Path(entry.path), prefix)
                if id_num is not None:
                    max_num = id_num if max_num is None else max(max_num, id_num)
    except (FileNotFoundError, NotADirectoryError):
        print(0)
        return 0

    print(0 if max_num is None else max_num + 1)
    return 0


def format_doc_line(doc: Document, extra: str = "") -> str:
    doc_id = doc.doc_id or str(doc.fields.get("id", "?"))
    status = str(doc.fields.get("status", "?"))
    title = str(doc.fields.get("title", ""))
    summary_key = KIND_SPEC[doc.folder_kind]["required_field"]
    summary = str(doc.fields.get(summary_key, ""))
    line = f"  {doc_id} [{status}] {title} — {summary}"
    if extra:
        line = f"{line} ({extra})"
    return line


def cmd_list(root: pathlib.Path, open_only: bool) -> int:
    if not root.is_dir():
        print(f"{root}: planning directory not found", file=sys.stderr)
        return 1

    docs, _ = load_documents(root, include_body=False)
    tasks: list[Document] = []
    decisions: list[Document] = []

    for doc in docs:
        raw_id = doc.fields.get("id")
        doc_num = parse_doc_id(raw_id)
        if doc_num is not None:
            doc.doc_id = raw_id
            doc.doc_num = doc_num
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
        elif not open_only and status in ("done", "cancelled"):
            closed_tasks.append(task)

    proposed: list[Document] = []
    accepted: list[Document] = []
    closed_decisions: list[Document] = []
    for decision in decisions:
        status = decision.fields.get("status")
        if status == "proposed":
            proposed.append(decision)
        elif status == "accepted":
            accepted.append(decision)
        elif not open_only and status in ("rejected", "superseded"):
            closed_decisions.append(decision)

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
    if closed_tasks:
        sections.append(("Closed tasks", [format_doc_line(d) for d in closed_tasks]))
    if proposed:
        sections.append(("Proposed decisions", [format_doc_line(d) for d in proposed]))
    if accepted:
        sections.append(("Accepted decisions", [format_doc_line(d) for d in accepted]))
    if closed_decisions:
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
    p_next = sub.add_parser("next-id", help="Print the next numeric ID for a document kind.")
    p_next.add_argument("kind", choices=tuple(KIND_SPEC), help="Document kind.")
    p_list = sub.add_parser("list", help="List planning documents grouped for picking next work.")
    p_list.add_argument(
        "--open",
        action="store_true",
        help="Hide done, cancelled, rejected, and superseded documents.",
    )

    for subparser in (p_validate, p_next, p_list):
        subparser.add_argument(
            "root",
            nargs="?",
            default="./planning",
            help="Path to the planning folder (default: ./planning).",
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
