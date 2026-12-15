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

Use `.github/PULL_REQUEST_TEMPLATE.md`. Sections: summary, related issue (`Closes #`),
testing checklist, additional notes, references.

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

## G1 — Repository settings

Show each command below to the user and **ask for confirmation before running it**.
These calls change repo settings.

Check the current state first, so the step is safe to re-run:

```bash
gh repo view <owner>/<repo> --json squashMergeAllowed,mergeCommitAllowed,rebaseMergeAllowed,deleteBranchOnMerge
gh api repos/<owner>/<repo>/private-vulnerability-reporting   # public repos only
```

Then apply what differs:

```bash
# Dependabot alerts and security updates
gh api -X PUT repos/<owner>/<repo>/vulnerability-alerts --silent
gh api -X PUT repos/<owner>/<repo>/automated-security-fixes --silent

# Private vulnerability reporting — PUBLIC repos only; skip on private repos
gh api -X PUT repos/<owner>/<repo>/private-vulnerability-reporting

# Squash merge only
gh api -X PATCH repos/<owner>/<repo> \
  --field allow_squash_merge=true \
  --field allow_merge_commit=false \
  --field allow_rebase_merge=false \
  --field squash_merge_commit_title=PR_TITLE \
  --field squash_merge_commit_message=PR_BODY \
  --field delete_branch_on_merge=true
```

On a private repo, skip private vulnerability reporting and record it as skipped in the
final report. SECURITY.md (SKILL.md Step 3), the README Security section (SKILL.md Step 2) and the issue
template config (G3) already use the private-repo wording.

If a call fails (for example the plan does not support the feature), do not claim the
setting in AGENTS.md; report it as skipped.

Verify with:
```bash
gh repo view <owner>/<repo> --json squashMergeAllowed,mergeCommitAllowed,rebaseMergeAllowed,deleteBranchOnMerge
```

---

## G2 — Labels

List the labels the repo already has (`gh label list --json name -q '.[].name'`) and
compare them with `labels.yml` below. `prune: true` deletes every existing label that is
not in the file (except `prune-ignore`), and GitHub creates defaults such as `invalid`
and `wontfix`. Show the user the exact labels that would be deleted, and add the ones
they want to keep to the file or to `prune-ignore`.

Create `.github/labels.yml`. **Important:** hex color values that start with a digit
MUST be quoted as strings — YAML will misparse them as numbers otherwise (e.g. `"0075ca"`
not `0075ca`). This breaks `klaasnicolaas/action-label-blueprint`.

```yaml
labels:
  # Issue types
  - name: bug
    color: d73a4a
    description: Something isn't working

  - name: enhancement
    color: a2eeef
    description: New feature or request

  - name: chore
    color: ededed
    description: Maintenance tasks, tooling, dependencies

  - name: refactor
    color: fbca04
    description: Code restructuring without behavior change

  - name: test
    color: "0e8a16"
    description: Adding or fixing tests

  - name: documentation
    color: "0075ca"
    description: Improvements or additions to documentation

  # Triage
  - name: duplicate
    color: cfd3d7
    description: This issue or pull request already exists

  - name: good first issue
    color: 7057ff
    description: Good for newcomers

  - name: help wanted
    color: "008672"
    description: Extra attention is needed

  - name: question
    color: d876e3
    description: Further information is requested
```

Create `.github/workflows/sync-labels.yml`:

```yaml
name: Sync labels

on:
  push:
    branches: [<branch>]
    paths:
      - .github/labels.yml
  workflow_dispatch:

permissions:
  contents: read
  issues: write

jobs:
  labels:
    runs-on: ubuntu-latest
    steps:
      - name: Check out repository
        uses: actions/checkout@v4

      - name: Synchronize labels
        uses: klaasnicolaas/action-label-blueprint@v1
        with:
          prune: true
          prune-ignore: |
            pinned
            security*
```

Commit separately:
```
ci: add labels definition file
ci: add sync labels workflow
```

---

## G3 — Issue templates

Create `.github/ISSUE_TEMPLATE/general.md`:

```markdown
---
name: Issue
about: Report a bug, request a feature, or raise any other topic.
---

## Summary

<!-- What is this issue about? Be concise. -->

## Acceptance criteria

<!-- How do we know this issue is resolved? Use a checklist if helpful. -->

- [ ] 

## Additional notes

<!-- Context, constraints, screenshots, reproduction steps — anything else relevant. -->

-

## References

<!-- Related issues, PRs, docs, or external links. -->

- [Label](URL)
```

Create `.github/ISSUE_TEMPLATE/config.yml`. Public repo (private vulnerability
reporting enabled in G1):

```yaml
blank_issues_enabled: false

contact_links:
  - name: Report a vulnerability
    url: https://github.com/<owner>/<repo>/security/advisories/new
    about: Please report security vulnerabilities privately. Do not open a public issue.
```

Private repo: write only `blank_issues_enabled: false` and omit `contact_links`, because
the advisory form does not exist there. SECURITY.md carries the contact instead.

Commit separately:
```
ci: add general issue template
ci: add issue template config to disable blank issues
```
(On a public repo, end the second message with "and add security contact link".)

---

## G4 — Pull request template

Skip this step for **Direct to default branch**: there are no pull requests.

Create `.github/PULL_REQUEST_TEMPLATE.md`:

```markdown
## Summary

<!-- What does this PR do? Be concise. -->

## Related issue

Closes #

## Testing

<!-- What did you verify? Add or remove items as needed. -->

- [ ] Tested locally
- [ ] No regressions in existing functionality

## Additional notes

<!-- Context, constraints, screenshots — anything else relevant. -->

-

## References

<!-- Related issues, PRs, docs, or external links. -->

- [Label](URL)
```

Commit: `ci: add pull request template`

---

## G5 — Branch ruleset

**Direct to default branch:** use the payload below without the `pull_request` rule, so only
`deletion` and `non_fast_forward` remain, and skip the table.

Build the payload from the solo/team answers:

| Answer | `required_approving_review_count` | `require_code_owner_review` |
| --- | --- | --- |
| Solo | `0` | `false` |
| Team | the number the user gave | `true` or `false` as the user chose |

The protected branches follow the branching strategy: `<branch>` for GitHub Flow and
trunk-based; `<branch>` and `develop` for Gitflow (create `develop` from `<branch>` if it
does not exist, and make one ruleset per branch, named after it).

List existing rulesets first, so the step is idempotent:

```bash
gh api repos/<owner>/<repo>/rulesets --jq '.[] | {id, name, enforcement}'
```

- No ruleset named `<branch>` exists → create it with `POST`.
- One exists → show the user the differences and update it with
  `PUT repos/<owner>/<repo>/rulesets/<id>` using the same payload. Never create a duplicate.

Show the command and payload, and **ask for confirmation before running it**:

```bash
gh api -X POST repos/<owner>/<repo>/rulesets \
  --input - <<'EOF'
{
  "name": "<branch>",
  "target": "branch",
  "enforcement": "active",
  "conditions": {
    "ref_name": {
      "include": ["refs/heads/<branch>"],
      "exclude": []
    }
  },
  "rules": [
    { "type": "deletion" },
    { "type": "non_fast_forward" },
    {
      "type": "pull_request",
      "parameters": {
        "required_approving_review_count": <N>,
        "dismiss_stale_reviews_on_push": true,
        "require_code_owner_review": <true|false>,
        "require_last_push_approval": false,
        "required_review_thread_resolution": true
      }
    }
  ]
}
EOF
```

If the API refuses (for example rulesets on a private repo need a paid plan), skip this
step, remove the ruleset bullets from AGENTS.md, and report it as skipped.

**Follow-up:** status checks cannot be required until CI exists. Once it does, add a
`required_status_checks` rule to this ruleset.

No file to commit — this is a GitHub-side setting. Document it in AGENTS.md (see "AGENTS.md sections" above).

---

## G6 — Dependabot

If `.github/dependabot.yml` exists, add the missing ecosystems and keep the rest.
Otherwise create it with the stack-independent entry:

```yaml
version: 2
updates:
  - package-ecosystem: github-actions
    directory: /
    schedule:
      interval: weekly
      day: monday
```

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
