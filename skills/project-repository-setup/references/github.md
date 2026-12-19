# GitHub

Read this file when the remote host is `github.com`. It adds the GitHub-specific parts to
the shared workflow in [SKILL.md](../SKILL.md). Every GitHub setting below changes the repo,
so show each command and **ask for confirmation before running it**.

## Preflight

```bash
gh auth status
gh repo view --json nameWithOwner,description,visibility,defaultBranchRef,viewerPermission,licenseInfo
```

- If `gh auth status` fails, stop and ask the user to run `gh auth login`.
- `viewerPermission` must be `ADMIN` to change repo settings and rulesets. Otherwise do
  the file steps only, skip G1 and G5, and say so in the final report.
- If there is no GitHub remote yet, ask for the `owner/repo` path (or read
  `git remote get-url origin`).

## Inspect

| What | How |
| --- | --- |
| Default branch | `gh repo view --json defaultBranchRef -q .defaultBranchRef.name`. Empty repo (null): `git branch --show-current`, then ask. |
| Visibility | `gh repo view --json visibility -q .visibility` (`PUBLIC`, `PRIVATE` or `INTERNAL`). Treat anything but `PUBLIC` as private. |
| License | Cross-check the LICENSE file with `gh repo view --json licenseInfo`. If the ID is `NOASSERTION` or unclear, ask. |

If a LICENSE file is to be created, fetch the text with `gh api licenses/<key> --jq .body`
and fill in the year and holder.

## AGENTS.md sections

Add these where the AGENTS.md template in SKILL.md says "platform sections". Make them match
what G1 and G5 actually apply.

### `<branch>` ruleset (under "Branching strategy")

<Gitflow only: say the same ruleset also protects `develop`.>
<Direct to default branch: replace this whole subsection with: "Force pushes and branch
deletion on `<branch>` are blocked by a ruleset. Pushes are otherwise unrestricted." Leave
out the "Pull requests" section below as well.>

These rules are enforced by a GitHub ruleset and repository merge settings:

- Pull request required before merging (<N> approvals<, code owner review required>; stale reviews dismissed on new push; all review threads must be resolved)
- Force pushes blocked; branch deletion blocked
- Only squash merge is allowed; merge commits and rebase merge are disabled
- Squash commit title = PR title; squash commit body = PR body
- Branch is automatically deleted on GitHub after merge; delete it locally too (`git branch -d <branch>`)

Follow-up: no status checks are required yet. Add a `required_status_checks` rule to the
ruleset once CI is set up.

## Issues

Use `.github/ISSUE_TEMPLATE/general.md`. Blank issues are disabled.
Labels are defined in `.github/labels.yml` and synced via the `sync-labels` workflow on
push to `<branch>`.

<public repo:>
For security vulnerabilities, do not open a public issue — use the private advisory form
linked in the issue template chooser (GitHub Security tab).
<private repo:>
For security vulnerabilities, do not open a public issue — follow [SECURITY.md](SECURITY.md).

## Pull requests

Use `.github/PULL_REQUEST_TEMPLATE.md`. Sections: summary, related task and issue
(`Task: T-`, plus `Closes #` only when a linked host issue exists), testing checklist,
additional notes, references.
<If local-project-management is not available: describe only `related issue (Closes #)` instead of `Task: T-`.>

## Security wording

On a **public** repo, use GitHub's private vulnerability reporting.

README "Security" section:

```markdown
To report a vulnerability, please use GitHub's private vulnerability reporting via the
Security tab. Do not open a public issue. See [SECURITY.md](SECURITY.md) for details.
```

SECURITY.md: replace the "Please do not open a public issue. ..." paragraph with:

```markdown
Please do not open a public issue. Report it privately through
GitHub's "Report a vulnerability" button in the Security tab.
```

On a private repo, private vulnerability reporting is not available, so use the shared
contact wording from SKILL.md.

---

## Files and scripts

The files in this skill's `assets/github/` folder and the scripts in `scripts/` do the
repetitive work. Paths below are relative to the skill folder.

- **Copy the files** once, with
  `scripts/install-assets.sh --platform github --target <repo-dir> --branch <branch> --owner <owner> --repo <repo> --visibility public|private --indent <N> [--direct]`.
  It fills the placeholders, skips any file that already exists (merge those by hand, as
  the ground rules say), and takes `--dry-run`. `--direct` leaves out the PR template.
  Then **commit each file separately**, with the messages given in G2–G6 and in SKILL.md Step 4.
- **Run a settings script** (`github-settings.sh`, `github-ruleset.sh`) as a dry run first,
  show the user its output, and re-run with `--apply` only after they confirm. Without
  `--apply` they change nothing.

---

## G1 — Repository settings

`scripts/github-settings.sh <owner>/<repo> --visibility public|private [--apply]`

It prints the current merge settings, then enables Dependabot alerts and security
updates, private vulnerability reporting (**public repos only**) and squash-only merge with
branch deletion on merge. These calls change repo settings, so confirm before `--apply`.

On a private repo, private vulnerability reporting is skipped; record it as skipped in the
final report. SECURITY.md (SKILL.md Step 3), the README Security section (SKILL.md Step 2)
and the issue template config (G3) already use the private-repo wording.

If a call fails (for example the plan does not support the feature), do not claim the
setting in AGENTS.md; report it as skipped.

---

## G2 — Labels

Files: `assets/github/labels.yml` and `assets/github/workflows/sync-labels.yml`, installed
to `.github/`.

Before committing, list the labels the repo already has
(`gh label list --json name -q '.[].name'`) and compare them with `labels.yml`.
`prune: true` in the workflow deletes every existing label that is not in the file (except
`prune-ignore`), and GitHub creates defaults such as `invalid` and `wontfix`. Show the user
the exact labels that would be deleted, and add the ones they want to keep to the file or
to `prune-ignore`.

Hex color values that start with a digit MUST stay quoted as strings in `labels.yml`: YAML
misparses them as numbers otherwise (e.g. `"0075ca"` not `0075ca`). This breaks
`klaasnicolaas/action-label-blueprint`.

Commit separately:
```
ci: add labels definition file
ci: add sync labels workflow
```

---

## G3 — Issue templates

Files: `assets/github/ISSUE_TEMPLATE/general.md`, and `config.public.yml` or
`config.private.yml` installed as `.github/ISSUE_TEMPLATE/config.yml`.

The public config links the private advisory form (private vulnerability reporting, enabled
in G1). The private config only disables blank issues, because the advisory form does not
exist there; SECURITY.md carries the contact instead.

Commit separately:
```
ci: add general issue template
ci: add issue template config to disable blank issues
```
(On a public repo, end the second message with "and add security contact link".)

---

## G4 — Pull request template

Skip this step for **Direct to default branch**: there are no pull requests.

File: `assets/github/PULL_REQUEST_TEMPLATE.md`, installed to `.github/`.
If `local-project-management` is not available, replace the `## Related task and issue`
section in the copied `.github/PULL_REQUEST_TEMPLATE.md` with `## Related issue` and
`Closes #` only (removing `Task: T-`).

Commit: `ci: add pull request template`

---

## G5 — Branch ruleset

`scripts/github-ruleset.sh <owner>/<repo> <branch> [--approvals N] [--code-owner] [--direct] [--apply]`

Pick the flags from the answers:

| Answer | Flags |
| --- | --- |
| Direct to default branch | `--direct` (only `deletion` and `non_fast_forward`; no pull request rule) |
| Solo | `--approvals 0` |
| Team | `--approvals <N>`, plus `--code-owner` if the user chose CODEOWNERS review |

The protected branches follow the branching strategy: `<branch>` for GitHub Flow and
trunk-based; `<branch>` and `develop` for Gitflow (create `develop` from `<branch>` if it
does not exist, and run the script once per branch).

The script is idempotent: it looks for a ruleset named after the branch and creates it with
`POST` or updates it with `PUT`, never a duplicate. Show the user its dry-run output,
including the payload, and **ask for confirmation before `--apply`**. The templates are
`assets/github/ruleset.json` and `ruleset.direct.json`.

If the API refuses (for example rulesets on a private repo need a paid plan), skip this
step, remove the ruleset bullets from AGENTS.md, and report it as skipped.

**Follow-up:** status checks cannot be required until CI exists. Once it does, add a
`required_status_checks` rule to this ruleset.

No file to commit — this is a GitHub-side setting. Document it in AGENTS.md (see "AGENTS.md sections" above).

---

## G6 — Dependabot

File: `assets/github/dependabot.yml` (the stack-independent `github-actions` entry),
installed to `.github/`. If the repo already has one, add the missing ecosystems and keep
the rest.

Add one entry per detected ecosystem (`gomod`, `npm`, `pip`, `cargo`, `docker`) from
[references/stacks.md](references/stacks.md). If no stack is detected, keep only
`github-actions`; AGENTS.md already says what to add once the stack is chosen.

Commit:
```
ci: add Dependabot config for <ecosystems>
```

Body:
```
Schedules weekly dependency updates on Mondays for <ecosystems>.
```

---

## Optional extras for GitHub

- **CODEOWNERS** (`.github/CODEOWNERS`) — **required** if the user chose CODEOWNERS review in the ruleset
- **Pin GitHub Actions to commit SHAs** — replace tags such as `actions/checkout@v4` with
  the full commit SHA plus a version comment; the `github-actions` Dependabot entry keeps
  the pins updated

## Delivery

1. Push the setup branch and open a PR with the title `chore: project repository setup`. For
   **Direct to default branch**, push `<branch>` and skip the PR and the checks below.
2. After merge, verify the `sync-labels` workflow passes (check Actions tab)
3. If the sync-labels workflow fails with "color must be a string", quote the offending hex colors in `labels.yml` and open a fix PR

## Final report items

```markdown
### Configured on GitHub
- [x] Squash-only merge, delete branch on merge
- [x] Ruleset `<branch>` (<N> approvals) — created / updated
```

Typical skips: private vulnerability reporting on a private repo.
