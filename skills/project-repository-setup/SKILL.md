---
name: project-repository-setup
description: >
  Full professional repository setup for a new or existing project on any Git host,
  whatever the language stack and license. Full automation on GitHub; on Forgejo it
  applies settings through the API when FORGEJO_TOKEN is set; on Gitea and other hosts it
  creates the files and gives a checklist for the host's settings. Detects the default
  branch, visibility, license and stack from the repo, then sets up the rest. Use this skill
  whenever the user starts a new project, asks to "set up a repository", "scaffold
  a project", "set up GitHub settings", or wants to establish project conventions
  (branching, commits, labels, issue templates, PR templates, security policy).
  Also trigger when the user asks for any subset of: AGENTS.md, label sync workflow,
  branch protection rules, .editorconfig, Dependabot config, or AI attribution policy.
  Run through the full checklist even if the user only names one item — they likely
  want the whole setup.
---

# Repository Setup Skill

A step-by-step workflow to scaffold a new repository with professional conventions,
tooling, and documentation — mirroring what an experienced open-source maintainer would
set up before writing the first line of application code.

This file holds the steps every host shares. Host-specific steps live in a platform file.

Ground rules for every step:

- **Never overwrite an existing file.** Files created by the host's UI (README, LICENSE,
  .gitignore) and any existing AGENTS.md, .editorconfig or workflow are extended, not replaced.
- **Only document what is enforced.** Every rule written in AGENTS.md, SECURITY.md or the
  README must match an actual repo setting or file. If nothing enforces a rule, either
  drop it or word it as a convention ("by convention", "please"). If a platform step is
  skipped or fails, remove the matching claims from AGENTS.md before delivering.

## Choose the platform

Read `git remote get-url origin`, then read the matching platform file **before doing
anything else**, and follow it wherever this file says "platform file":

| Remote host | Platform file |
| --- | --- |
| `github.com` | [references/github.md](references/github.md) |
| A Forgejo instance (for example Codeberg or a self-hosted server), Gitea, GitLab or any other host | [references/forgejo.md](references/forgejo.md) |

If there is no remote yet, ask which host the project will live on. The platform file also
says which hosts and setups have been tested.

## Detect first, then ask

Before creating any file, inspect the repo and infer what you can. Ask the user only
for what cannot be inferred. The platform file gives the preflight, the commands for the
default branch, visibility and license, and what to do if the user lacks admin rights.

### Inspect

| What | How |
| --- | --- |
| Existing files | Check for README, LICENSE, .gitignore, AGENTS.md, .editorconfig, `planning/`, and the host's config folder (`.github/`, `.forgejo/`). Extend what exists without overwriting existing files. |
| Planning skill | Check whether the `local-project-management` skill is available in your skill list (delegate by skill name — never look up another skill by sibling path). If available, use its `next-id task` command against `planning/` to determine the setup task number `<n>` (`0` when `planning/` or `planning/tasks/` does not exist yet). If unavailable, note that `planning/` and the setup task will be skipped, and use `0` for the setup branch number. |
| License | Read the LICENSE file and identify the SPDX ID from its text. If no LICENSE exists, or the ID is unclear, ask. |
| Stack | Look for the marker files listed in [references/stacks.md](references/stacks.md) (`go.mod`, `package.json`, `pyproject.toml`, `Cargo.toml`, `Dockerfile`, …). If there are none, check `.gitignore` for a language template (see "Weak hints" in that file). A weak hint is not a detection: ask the user to confirm it. |
| Name, description | From the README title, the repo description or the manifest. |

### Ask

Ask in **one message**, and only for items still unknown:

- **Project name and one-line description**
- **License** — no default. Offer MIT, Apache-2.0, MPL-2.0, GPL-3.0, AGPL-3.0 or other.
- **Default branch** — only if it could not be detected (empty repo)
- **Branching strategy** — recommend **GitHub Flow** with the project's default branch
  (`<branch>`) as the single long-lived branch: short-lived feature branches, merged into
  `<branch>` via pull requests. Offer these alternatives, and let the answer be "other":
  - **GitHub Flow** (recommended) — as above.
  - **Trunk-based** — very short-lived branches (or direct commits), merged into `<branch>`
    at least daily, with unfinished work behind feature flags. Still PR-protected here.
  - **Gitflow** — a long-lived `develop` branch for integration, plus release and hotfix
    branches; `<branch>` holds released code only. Suits versioned, scheduled releases.
  - **Direct to default branch** — commits go straight to `<branch>`, no pull requests.
    Offer it only for a **solo, private** repository where a bad push is cheap to undo,
    such as a docs-only or notes repo. Do not offer it for a team, and do not offer it if
    something publishes or deploys from `<branch>`.
  If the user has no preference, use GitHub Flow.
- **Solo or team?**
  - Solo: pull requests required, 0 required approvals.
  - Team: how many approvals are required, and whether CODEOWNERS review is required
    (if yes, a CODEOWNERS file is created as an optional extra, because the rule does nothing without one).
- **Stack** — only if no marker file was found. If `.gitignore` hints at a stack, ask "Looks like <stack>, correct?". "Not decided yet" is a valid answer.
- **Indent size** — default: 4 spaces globally, 2 for YAML. Stack overrides come from
  [references/stacks.md](references/stacks.md). If an `.editorconfig` exists, keep its values.
- **Security contact** — private repos and non-GitHub hosts (an email or other contact for SECURITY.md)

---

## Step 1 — AGENTS.md and CLAUDE.md

Create `AGENTS.md` as the primary guidance file for AI coding assistants. `CLAUDE.md`
is a one-line redirect so Claude Code's default lookup still works. If either file
exists, add the missing sections instead of replacing it.

**AGENTS.md** must include these sections (add more as the project evolves). Fill the
platform sections from the platform file, and make them match what the platform steps
actually apply:

```markdown
# AGENTS.md

This file provides guidance to AI coding assistants when working with code in this repository.

## Project

<Name>: <one-line description>.

The project is in its initial setup phase — no application code exists yet. Update this file as the stack and architecture are established.

## Conventional commits

Commit messages follow the [Conventional Commits](https://www.conventionalcommits.org/) specification:

    <type>(<scope>): <description>

Types: `feat`, `fix`, `docs`, `chore`, `refactor`, `test`, `ci`.

- Keep the description short and in the imperative mood ("add", not "added").
- Scope is optional.
- Breaking changes get a `!` after the type (`feat!:`) and a `BREAKING CHANGE:` footer.

If pull requests are squash-merged, the commit title comes from the PR title, so write PR titles in this format too.

## Branching strategy

<strategy sentence, chosen from the answer:>
- GitHub Flow: This project uses GitHub Flow: feature branches merge into `<branch>` via pull requests.
- Trunk-based: This project uses trunk-based development: short-lived branches merge into `<branch>` via pull requests, at least daily; unfinished work stays behind feature flags.
- Gitflow: This project uses Gitflow: feature branches merge into `develop` via pull requests; `release/*` branches are cut from `develop` and merged into `<branch>` (tagged); `hotfix/*` branches are cut from `<branch>` and merged back into both. `<branch>` holds released code only.
- Direct to default branch: This project is solo and private, so commits go directly to `<branch>`. There are no pull requests.
- Other: describe the user's strategy in one or two sentences.

By convention, branch names follow the format `<type>/<task-number>-<short-description>`,
where `<task-number>` is the bare number from a local task ID (for example,
`feat/12-recurring-event-checklist` for task `T-12`).
<If local-project-management is not available: use `<type>/<issue-number>-<short-description>` instead.>
<Gitflow only: also list `release/<version>` and `hotfix/<version>`.>

<If local-project-management is available, include this section (omit it when the skill is unavailable):>
## Planning

By convention, project tasks and decisions live in `planning/` (`planning/tasks/` and
`planning/decisions/`) following version 1 of the
[planning folder specification](https://github.com/MonkeEngineer/personal-agent-skills/blob/main/skills/local-project-management/references/format.md).
Nothing validates `planning/` automatically yet. To create a task, use the
`local-project-management` skill (or add a file in `planning/tasks/` with the next `T-<n>`
ID and a one-line `goal`).

<platform sections: ruleset or branch protection, issues, pull requests; see the platform file>

## Commits and AI attribution

This project follows the `Assisted-by` convention from Fedora's
[AI-Assisted Contributions Policy](https://docs.fedoraproject.org/en-US/council/policy/ai-contribution-policy/).

- When an AI tool meaningfully contributed to a commit or pull request (code, tests, docs, design),
  add a trailer at the end of the commit message or PR description:

      Assisted-by: AGENT_NAME:MODEL_VERSION

- Do not add `Co-Authored-By` for AI tools. The human committer is the author.
- Do not add `Signed-off-by` on behalf of a human. Only the human submitter can sign off.
- Do not add the trailer for trivial help (autocomplete, typo fixes, answering a question).
- The human committer reviews, understands and is responsible for every line in the commit.
```

If no stack was detected, also add the "No stack yet" paragraph from
[references/stacks.md](references/stacks.md) under "Project".

**CLAUDE.md** (one line):
```markdown
See [AGENTS.md](AGENTS.md).
```

Commit each file separately:
```
docs: add AGENTS.md with project guidance for AI assistants
docs: add CLAUDE.md redirect to AGENTS.md
```

---

## Step 2 — README.md

If a README already exists (for example from the host's UI), add the missing sections
and keep the rest. If not, create one.

Required sections:

```markdown
# <Project Name>

<One-line description>

## Security

To report a vulnerability, please follow [SECURITY.md](SECURITY.md). Do not open a public issue.

## License

This project is licensed under the [<License Name>](<LICENSE-file>) (<SPDX-ID>): you can
use, modify, and distribute it freely, but <key copyleft/restriction in plain language>.
```

The platform file may replace the Security wording (GitHub public repos do).

Use the detected SPDX ID. Plain-language license line (the text after "but"):

| SPDX ID | License line |
| --- | --- |
| `MIT` | you can use, copy, modify and distribute it freely, as long as you keep the copyright and license notice. |
| `Apache-2.0` | you can use, modify, and distribute it freely, as long as you keep the copyright and license notice and state significant changes; it also includes an express patent grant. |
| `MPL-2.0` | you can use, modify, and distribute it freely, but changes to the MPL-licensed files must be released under the same license; you can combine it with code under other licenses in a larger work. |
| `GPL-3.0` | you can use, modify, and distribute it freely, but if you distribute a modified version, you must make its source available under the same license. |
| `AGPL-3.0` | you can use, modify, and distribute it freely, but if you run a modified version as a network service, you must make the source of your modifications available under the same license. |

For any other license, write a one-sentence summary and link to the license text.

Commit: `docs: add readme with project title and description` (initial), then separate commits for each section added.

---

## Step 3 — SECURITY.md

```markdown
# Security Policy

Only the latest `<branch>` branch receives security fixes.

## Reporting a vulnerability

Please do not open a public issue. Report it privately to <security contact>.

Include steps to reproduce and the affected version or commit.
Reports that cannot be reproduced may be closed.

There is no bug bounty.
```

The platform file may replace the "Please do not open a public issue" paragraph (GitHub
public repos use private vulnerability reporting instead of a contact).

Commit: `docs: add SECURITY.md with vulnerability reporting policy`

---

## Step 4 — .editorconfig

If an `.editorconfig` exists, add the missing blocks and keep the rest. Otherwise copy the
stack-independent base, `assets/editorconfig`, to `.editorconfig` with `__INDENT__` replaced
by the indent size (`scripts/install-assets.sh` does this for every platform). The base sets
UTF-8, LF line endings, a final newline, no trailing whitespace, the indent size, 2 spaces for
YAML, and keeps trailing whitespace in Markdown (two spaces are a valid line break).

Then append the overrides for the detected stack from
[references/stacks.md](references/stacks.md) (Go and Makefile tabs, Python 4 spaces,
JS/TS 2 spaces). With no stack, keep only the base.

Commit:
```
chore: add .editorconfig
```

Include a brief body explaining what was set:
```
Sets consistent editor defaults:
- UTF-8 encoding, LF line endings, final newline, no trailing whitespace
- <N>-space indentation globally
- 2-space indentation for YAML files
- Trailing whitespace preserved in Markdown (two spaces = line break)
- <one line per stack override, e.g. "Tabs for Go files and Makefiles">
```


---

## Step 5 — Platform steps

Follow the platform file's numbered steps in order, committing each file separately. The
template files live in `assets/` and the runnable steps in `scripts/`; the platform file says
which to use. Scripts that change a host are dry runs until given `--apply`, so show the
user the dry-run output and get their confirmation first. These
cover host settings, labels, issue and PR templates, branch protection and dependency
updates, as far as the host supports them. Skip any step the platform file marks as not
applicable to the chosen strategy.

---

## Step 6 — Optional extras

At the end, offer these to the user as a short list. Do not create any of them unless
they say yes:

- **CONTRIBUTING.md** — how to set up, branch, commit and open a PR (link to AGENTS.md conventions)
- **CODE_OF_CONDUCT.md** — for example the Contributor Covenant
- **TRADEMARKS.md** — if the project name or logo needs protecting
- The extras listed in the platform file (for example CODEOWNERS)

Commit each accepted extra separately, with a `docs:` or `ci:` Conventional Commit message.

---

## Step 7 — Planning folder and setup task

Check whether the `local-project-management` skill is available (by skill name; never read
another skill's files by sibling path, and never write `planning/` from a copy of the
format).

- **If `local-project-management` is not available:** skip `planning/` and the setup task,
  leave out the "Planning" section and local-task branch wording from `AGENTS.md`, and list
  the skip with its reason in the final report.
- **If `local-project-management` is available:** run this step on every host (GitHub,
  Forgejo, Gitea, or others) as the last commit before delivery:
  1. Follow `local-project-management`'s **Start a planning folder** operation. If
     `planning/` already exists, leave all existing files untouched.
  2. Using the setup task number `<n>` obtained during Inspect (`0` in a fresh folder, or
     the number `next-id task` returned when `planning/` already existed), create task
     `T-<n>` at `planning/tasks/<NNNN>-project-repository-setup.md` with:
     - `title`: `Project repository setup`
     - `status`: `done`
     - `goal`: `Repository conventions, settings, and project files are in place`
     - `branch`: `chore/<n>-project-repo-setup` — leave `branch` empty or omitted under
       **Direct to default branch**
     - `closed_by`: leave empty or omitted (the pull request does not exist yet when this
       commit is written; record it later with an ordinary update)
     - Body: `## Goal` stating the desired outcome and how completion is recognised,
       followed by the setup checklist and the final report (`Created`, `Skipped`,
       `Follow-ups`, and `Delivery` noting that the branch will be pushed)
  3. Do not record setup choices (such as license, branching strategy, or indent size) as
     decision documents.
  4. Validate `planning/` using `local-project-management`'s **Validate** operation and fix
     any reported issue before committing.
  5. Commit:
     ```
     docs: add planning folder and setup task T-<n>
     ```

---

## Putting it all together

1. Determine the setup task number `<n>` during Inspect (`next-id task` via
   `local-project-management`, or `0` if `planning/` does not exist or the skill is
   unavailable). Create the setup branch: `chore/<n>-project-repo-setup`. For
   **Direct to default branch**, skip the branch and commit on `<branch>` instead.
2. Work through Steps 1–5 in order, committing each piece separately as shown
3. Offer the optional extras from Step 6
4. Run Step 7 to write `planning/` and the setup task `T-<n>` as the last commit before
   delivery (or skip if `local-project-management` is unavailable)
5. Deliver as described in the platform file's "Delivery" section

## Final report

Finish with a checklist, for example:

```markdown
### Created
- [x] AGENTS.md, CLAUDE.md
- [x] ...
- [x] planning/ folder and setup task T-<n>
<platform file's "Final report items">
### Skipped
- [ ] Stack-specific .editorconfig and Dependabot entries — no stack chosen yet
- [ ] planning/ folder and setup task — local-project-management skill not installed (only when unavailable)
### Follow-ups
- [ ] Add required status checks once CI exists
### Delivery
<PR link, or the pushed branch>
```

List every skipped item with the reason.

## AI attribution reminder

Every commit message and PR description in this setup must end with:
```
Assisted-by: <agent>:<model>
```
Fill `<agent>` and `<model>` with the agent and model actually running this session
(for example from the system prompt or environment). Do not copy an example value.
If you cannot tell which model you are, ask the user.
Do NOT use `Co-Authored-By` for AI tools.
