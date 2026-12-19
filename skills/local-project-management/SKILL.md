---
name: local-project-management
description: >
  Manage repository-local planning in a versioned planning/ folder using typed,
  frontmatter-described Markdown documents (tasks answering "what is the goal?" and
  decisions answering "why?"). Use this skill whenever the user wants to start a
  planning folder, create or update a task or decision, record an architectural or
  project decision, supersede a decision, list open work, answer "what's next", or
  validate the planning/ folder.
---

# Local Project Management Skill

Manage repository-local planning documents under `planning/` at the repository root.
The canonical schema, restricted frontmatter subset, statuses, linking rules, and branch
naming convention live in [references/format.md](references/format.md) — read and follow
it rather than guessing field names or syntax.

Supporting files inside this skill folder:

- [references/format.md](references/format.md): canonical format version 1 specification
- `assets/README.md`, `assets/task.md`, `assets/decision.md`: starter templates
- `scripts/planning.py`: dependency-free Python 3 script for `validate`, `next-id`, and `list`

## Ground rules

- **Ask for the goal or why first.** Never create a task without a stated one-line goal,
  and never create a decision without a stated reason (`why`). If the user has not
  supplied it, ask first and do not write the file yet.
- **Always validate after writing.** Run `python3 <skill-dir>/scripts/planning.py validate`
  after every create, update, or folder setup, and resolve any reported errors before
  finishing.
- **Never renumber an existing document** except to resolve a duplicate ID reported by
  `validate`, and ask the user before renumbering.
- **Never create or update host issues.** Local `planning/` files are the source of truth.
  A task may carry a hand-filled `issue` link, but it is never synced with a host tracker.
- **Never overwrite existing files** when starting a planning folder in a repository that
  already has `planning/`.

## Operation 1 — Start a planning folder

Use this when initializing `planning/` in a repository (including when invoked by
`project-repository-setup`):

1. Leave any existing files under `planning/` untouched.
2. If `planning/README.md` does not exist, copy `assets/README.md` to `planning/README.md`.
3. Create `planning/tasks/` if it does not exist. (`planning/decisions/` can be created
   when the first decision is added.)
4. If also creating an initial task (such as a repository setup task), follow Operation 2
   below using `next-id task`.
5. Run `python3 <skill-dir>/scripts/planning.py validate` and confirm it exits 0.

## Operation 2 — Create a task or decision

1. Confirm whether the document is a `task` (answers "what is the goal?") or a `decision`
   (answers "why?").
2. Ensure you have the one-line `goal` (task) or `why` (decision), plus enough detail to
   write the required body section (`## Goal` or `## Why` per
   [references/format.md](references/format.md)). If missing, ask the user before writing
   anything.
3. Get the next number from the script (never scan or guess by hand):

   ```bash
   python3 <skill-dir>/scripts/planning.py next-id task
   # or
   python3 <skill-dir>/scripts/planning.py next-id decision
   ```

   This prints the integer `<n>` (`0` if none exist yet, otherwise highest existing number
   plus one). The document ID is `T-<n>` or `D-<n>`.
4. Copy `assets/task.md` or `assets/decision.md` to `planning/<kind>s/<NNNN>-<slug>.md`
   (4-digit zero-padded number, lowercase kebab-case slug; see
   [references/format.md](references/format.md)).
5. Replace all placeholders with real values. Set `created` and `updated` to today's ISO
   date (`YYYY-MM-DD`). Add optional fields (`plan`, `depends_on`, `implements`, `branch`,
   `closed_by`, `issue`, `supersedes`) only when needed, keeping frontmatter within the
   single-line YAML subset in [references/format.md](references/format.md).
6. For a task, suggest a branch name using the bare task number:
   `<type>/<n>-<short-description>` (for example `feat/12-add-search-index`). Decisions
   never have branches.
7. Run `python3 <skill-dir>/scripts/planning.py validate` and fix any reported issues.

## Operation 3 — Update a task or decision

1. Read the existing document and update `status` following the lifecycle in
   [references/format.md](references/format.md):
   - Task: `todo` -> `in-progress` -> `done`; `todo` or `in-progress` -> `cancelled`.
   - Decision: `proposed` -> `accepted` or `rejected`; `accepted` -> `superseded`.
2. Refresh `updated` to today's ISO date (`YYYY-MM-DD`).
3. When a task finishes (`done`), record `closed_by` with the closing commit SHA or PR
   reference when available.
4. When superseding a decision, edit **both** files so links stay consistent:
   - Old decision: set `status: superseded`, `superseded_by: D-<new>`, and refresh `updated`.
   - New decision: include `D-<old>` in `supersedes: [...]` and refresh `updated`.
5. Run `python3 <skill-dir>/scripts/planning.py validate` and fix any reported issues.

## Operation 4 — List and pick next

1. Run:

   ```bash
   python3 <skill-dir>/scripts/planning.py list --open
   ```

   Omit `--open` if the user asks to see completed, cancelled, rejected, or superseded items
   as well.
2. Summarize the open tasks and pending (`proposed`) decisions from the output.
3. Recommend the next task to work on:
   - First, any `in-progress` task (finish started work first).
   - Otherwise, the first task under `Ready` (lowest ID whose `depends_on` entries are all
     `done`).
   - Mention tasks under `Blocked` separately along with the dependencies they are waiting on.

## Operation 5 — Validate

1. Run:

   ```bash
   python3 <skill-dir>/scripts/planning.py validate
   ```

2. If it exits 0 with no output, report that `planning/` is valid.
3. If it exits non-zero, report each problem with its file (and line number where shown).
   Fix formatting, field, or link issues as appropriate, but ask the user before
   renumbering any duplicate ID.
