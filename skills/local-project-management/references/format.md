# Planning Folder Format Specification (v1)

This document is the canonical specification for version 1 of the repository-local `planning/` folder format. Skills, contributors, and indexers follow this specification as the single source of truth.

## Purpose and design

Planning documents live in the repository alongside code so people, AI assistants, and code indexers can read them offline without relying on a host issue tracker. Local files are the source of truth, even when the host provides an issue tracker: a task may link to a host issue, but it is never synced automatically.

Format version 1 defines two document kinds, each answering one question:

- **Task (`task`):** answers **"what is the goal?"**
- **Decision (`decision`):** answers **"why?"**

"How" and "when" are not separate kinds. *How* lives in a task's body, its branch, or a linked plan document. *When* lives in document statuses and dates.

## Folder layout

The planning folder lives at `planning/` in the repository root:

```text
planning/
  README.md
  tasks/
    0000-project-repository-setup.md
    0001-add-search-index.md
  decisions/
    0000-use-local-planning-folder.md
```

- Every kind has its own plural subfolder directly under `planning/`: `planning/tasks/` and `planning/decisions/`.
- Future kinds are added as sibling subfolders under `planning/` without altering existing folders.
- `planning/README.md` is required. Subfolders may be created when the first document of that kind is added, though `planning/tasks/` is typically created at setup time.

## README contract

`planning/README.md` declares the format version in its YAML frontmatter so an indexer or tool can identify the folder before scanning documents:

```yaml
---
format: planning
format_version: 1
spec: https://github.com/MonkeEngineer/personal-agent-skills/blob/main/skills/local-project-management/references/format.md
---
```

Required frontmatter fields in `planning/README.md`:

| Field | Type | Required value |
| --- | --- | --- |
| `format` | string | `planning` |
| `format_version` | integer | `1` |
| `spec` | string | URL of this canonical specification |

The Markdown body briefly explains what the `planning/` folder is, what `tasks/` and `decisions/` hold, and links to the canonical specification so a reader without the skill understands the folder.

## Document IDs and file names

Each document has a kind-prefixed integer ID:

- Tasks: `T-0`, `T-1`, `T-2`, ...
- Decisions: `D-0`, `D-1`, `D-2`, ...

Rules:

- Numbers are non-negative integers without leading zeros (`T-0`, `T-12`, never `T-00` or `T-01`).
- Numbers are sequential and independent per kind. The next ID for a kind is `0` when no documents of that kind exist, otherwise the highest existing number for that kind plus one. Gaps from deleted or moved numbers are not backfilled.
- IDs must be unique per kind across the `planning/` folder.
- File names follow `<NNNN>-<slug>.md` inside `planning/<kind>s/`:
  - `<NNNN>` is the document's integer zero-padded to at least 4 digits (`0000`, `0001`, `0012`, `9999`, `10000`). Numbers with 5 or more digits are not zero-padded further.
  - `<slug>` is lowercase ASCII kebab-case (`[a-z0-9]+(?:-[a-z0-9]+)*`).
- The integer in the file name must equal the integer in frontmatter `id`, and the folder (`tasks` or `decisions`) must match frontmatter `kind` (`task` or `decision`).

## Frontmatter subset

Every planning document (and `planning/README.md`) begins with YAML frontmatter delimited by `---` on line 1 and a closing `---` on its own line.

To keep parsing deterministic without external YAML libraries, frontmatter uses a restricted single-line YAML subset:

- Every line between the opening and closing `---` must be a single `key: value` pair.
- Keys match `[a-z][a-z0-9_]*` and must not repeat within the same document.
- Supported value forms:
  - **Plain string:** single-line text not starting with `[`, `{`, `|`, `>`, `&`, `*`, `!`, `'`, `"`, `?`, `@`, `` ` ``, `%`, `#`, or `- `. Quote strings that contain `: `, ` #`, end with `:`, or need leading/trailing whitespace.
  - **Quoted string:** single-quoted `'...'` (`''` escapes a literal `'`) or double-quoted `"..."` (`\"` and `\\` escapes), on a single line.
  - **Integer:** non-negative base-10 digits (e.g. `1`).
  - **ISO date:** `YYYY-MM-DD` representing a valid calendar date (e.g. `2026-12-19`).
  - **Flow list:** `[item1, item2]` or `[]` on a single line, containing plain or quoted scalar items separated by commas (no nested lists or mappings).
- Optional fields may be omitted when unused, or set to `""` (strings) or `[]` (lists).

Anything outside this subset is a validation error, including:

- Indented lines, nested mappings, or block sequences (`- item`)
- Bare `key:` with no value on the same line
- Block scalars (`|`, `>`) or multi-line values
- Flow mappings (`{...}`)
- YAML anchors (`&`), aliases (`*`), or custom tags (`!`)
- Comments or blank lines inside frontmatter

## Shared envelope

All document kinds share these frontmatter fields:

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | string | Yes | Kind-prefixed ID (`T-0`, `D-0`) |
| `kind` | string | Yes | Document kind (`task` or `decision`) |
| `title` | string | Yes | Short, non-empty document title |
| `status` | string | Yes | Current lifecycle status (valid for `kind`) |
| `created` | date | Yes | Creation date (`YYYY-MM-DD`) |
| `updated` | date | Yes | Last-updated date (`YYYY-MM-DD`) |
| `plan` | string | No | Repo-relative path to a linked plan (for example `docs/plans/...`) |

## Task (`kind: task`)

A task states what the goal is. It lives in `planning/tasks/<NNNN>-<slug>.md`.

### Additional frontmatter fields

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `goal` | string | Yes | Non-empty one-line statement of the goal |
| `depends_on` | list of task IDs | No | Tasks that must finish before this task (`[T-0, T-2]`) |
| `implements` | list of decision IDs | No | Decisions this task implements (`[D-0]`) |
| `branch` | string | No | Git branch name for this task (empty or omitted when working directly on the default branch) |
| `closed_by` | string | No | Closing commit SHA or PR reference (for example `"PR #12"` or `a1b2c3d`) |
| `issue` | string | No | Link or reference to a host issue (informational only; never synced) |

### Task statuses and lifecycle

Allowed statuses: `todo`, `in-progress`, `done`, `cancelled`.

Lifecycle transitions:

- `todo` -> `in-progress` -> `done`
- `todo` -> `cancelled`
- `in-progress` -> `cancelled`

### Task body

A task body must contain a `## Goal` heading with non-empty content stating the desired outcome and how completion is recognised. Optional sections such as `## Steps` and `## Notes` come after `## Goal`.

## Decision (`kind: decision`)

A decision records why a choice was made. It lives in `planning/decisions/<NNNN>-<slug>.md`. Decisions never have branches.

### Additional frontmatter fields

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `why` | string | Yes | Non-empty one-line statement of the reason |
| `supersedes` | list of decision IDs | No | Decisions replaced by this decision (`[D-0]`) |
| `superseded_by` | decision ID | No | Single decision ID that replaced this decision (`D-1`) |

### Decision statuses and lifecycle

Allowed statuses: `proposed`, `accepted`, `rejected`, `superseded`.

Lifecycle transitions:

- `proposed` -> `accepted`
- `proposed` -> `rejected`
- `accepted` -> `superseded`

### Decision body

A decision body must contain a `## Why` heading with non-empty content covering:

- **Situation:** the context and problem being decided
- **Options considered:** the alternatives evaluated
- **Reason for the choice:** why this option was selected
- **Consequences:** what changes or follows from this decision

## Links and consistency

Links between planning documents use their prefixed IDs (`T-<n>`, `D-<n>`):

- `depends_on` on a task lists existing task IDs (`T-<n>`).
- `implements` on a task lists existing decision IDs (`D-<n>`).
- `supersedes` on a decision lists existing decision IDs (`D-<n>`).
- `superseded_by` on a decision names a single existing decision ID (`D-<n>`).
- `plan` on either kind holds a repo-relative path to a plan document (for example `docs/plans/...`).

Supersession consistency rules:

- If decision `D-B` lists `D-A` in `supersedes`, then `D-A` must exist, have `status: superseded`, and set `superseded_by: D-B`.
- If decision `D-A` sets `superseded_by: D-B`, then `D-A` must have `status: superseded`, and `D-B` must exist and list `D-A` in `supersedes`.
- Every decision with `status: superseded` must set `superseded_by` to an existing decision that lists it in `supersedes`.

## Branch naming

Task branches use the bare task number from the task ID:

```text
<type>/<task-number>-<short-description>
```

Example: `feat/12-add-search-index` refers to task `T-12`.

Decisions never have branches.

## Versioning

`planning/README.md` declares `format_version: 1`.

- **Compatible changes (keep version 1):** adding new optional fields or new optional body sections. Validators accept unknown keys in frontmatter as long as they conform to the restricted YAML subset.
- **Breaking changes (bump `format_version`):** adding a new required field, renaming or removing an existing field, changing status vocabularies, changing file naming rules, or relaxing/changing the frontmatter subset.
