---
name: project-repository-setup
description: >
  Full professional repository setup for a new GitHub project. Use this skill
  whenever the user starts a new project, asks to "set up a repository", "scaffold
  a project", "set up GitHub settings", or wants to establish project conventions
  (branching, commits, labels, issue templates, PR templates, security policy).
  Also trigger when the user asks for any subset of: AGENTS.md, label sync workflow,
  branch protection rules, .editorconfig, Dependabot config, or AI attribution policy.
  Run through the full checklist even if the user only names one item — they likely
  want the whole setup.
---

# Repository Setup Skill

A step-by-step workflow to scaffold a new GitHub repository with professional
conventions, tooling, and documentation — mirroring what an experienced open-source
maintainer would set up before writing the first line of application code.

## Gather information first

Before creating any file, ask the user (in one message) for anything that is not
already known from context:

- **Project name and one-line description** (for README and AGENTS.md)
- **License** — default: AGPL-3.0. Ask only if the project context hints at a different license.
- **Default branch name** — `master` or `main`? Check with `git branch --show-current` if already in a repo.
- **GitHub repo path** — `owner/repo`, needed for GitHub API calls and security advisory URL
- **Indent size preference** — default: 4 spaces globally, 2 for YAML

If the user is already inside a git repository, read `git remote get-url origin` to infer the GitHub path.

---

## Step 1 — AGENTS.md and CLAUDE.md

Create `AGENTS.md` as the primary guidance file for AI coding assistants. `CLAUDE.md`
is a one-line redirect so Claude Code's default lookup still works.

**AGENTS.md** must include these sections (add more as the project evolves):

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

## Branching strategy

This project uses GitHub Flow: `<branch>` is always deployable, feature branches merge
into it via pull requests, and releases are tags on `<branch>`. There are no long-lived
release branches.

Branch names follow the format `<type>/<issue-number>-<short-description>`.
Example: `feat/12-recurring-event-checklist`.

### `<branch>` ruleset

- Pull request required before merging (0 approvals; stale reviews dismissed; all threads must resolve)
- Force pushes blocked; branch deletion blocked
- Only squash merge is allowed; merge commits and rebase merge are disabled
- Squash commit title = PR title; squash commit body = PR body — write PR titles as conventional commits
- Branch is automatically deleted on GitHub after merge; delete locally too (`git branch -d <branch>`)
- Status checks will be added once CI is set up

## Branch rulesets

### `<branch>`

- Pull request required before merging (0 approvals required; stale reviews dismissed on new push; all review threads must be resolved)
- Force pushes blocked
- Branch deletion blocked
- Only squash merge is allowed; merge commits and rebase merge are disabled
- Squash commit title uses the PR title; squash commit body uses the PR body — write PR titles as conventional commits
- Branch is automatically deleted on GitHub after the PR is merged; delete the local branch too after merging (`git branch -d <branch>`)
- Status checks will be added once CI is set up

## Issues

Anyone can open an issue. Use `.github/ISSUE_TEMPLATE/general.md`. Blank issues are disabled.
Labels are applied manually. Labels are defined in `.github/labels.yml` and synced via the
`sync-labels` workflow on push to `<branch>`.

For security vulnerabilities, do not open a public issue — use the private advisory form
linked in the issue template chooser (GitHub Security tab).

## Pull requests

Restricted to collaborators. Use `.github/PULL_REQUEST_TEMPLATE.md`. Sections: summary,
related issue (`Closes #`), testing checklist, additional notes, references.

## Commits and AI attribution

This project follows the `Assisted-by` convention from Fedora's
[AI-Assisted Contributions Policy](https://docs.fedoraproject.org/en-US/council/policy/ai-contribution-policy/).

- When an AI tool meaningfully contributed to a commit or pull request (code, tests, docs, design),
  add a trailer at the end of the commit message or PR description:

      Assisted-by: AGENT_NAME:MODEL_VERSION

  Example: `Assisted-by: Claude:claude-opus-5-5`
- Do not add `Co-Authored-By` for AI tools. The human committer is the author.
- Do not add `Signed-off-by` on behalf of a human. Only the human submitter can sign off.
- Do not add the trailer for trivial help (autocomplete, typo fixes, answering a question).
- The human committer reviews, understands and is responsible for every line in the commit.
```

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

If a README already exists, add the missing sections. If not, create one.

Required sections:

```markdown
# <Project Name>

<One-line description>

## Security

To report a vulnerability, please use GitHub's private vulnerability reporting via the
Security tab. Do not open a public issue. See [SECURITY.md](SECURITY.md) for details.

## License

This project is licensed under the [<License Name>](<LICENSE-file>) (<SPDX-ID>): you can
use, modify, and distribute it freely, but <key copyleft/restriction in plain language>.
```

For AGPL-3.0, the license line reads:
> you can use, modify, and distribute it freely, but if you run a modified version as a
> network service, you must make the source of your modifications available under the same license.

Commit: `docs: add readme with project title and description` (initial), then separate commits for each section added.

---

## Step 3 — SECURITY.md

```markdown
# Security Policy

Only the latest `<branch>` branch receives security fixes.

## Reporting a vulnerability

Please do not open a public issue. Report it privately through
GitHub's "Report a vulnerability" button in the Security tab.

Include steps to reproduce and the affected version or commit.
Reports that cannot be reproduced may be closed.

There is no bug bounty.
```

Commit: `docs: add SECURITY.md with vulnerability reporting policy`

---

## Step 4 — GitHub repository settings

Run these `gh` commands (confirm with the user before running API-mutating calls):

```bash
# Enable private vulnerability reporting
gh api -X PUT repos/<owner>/<repo>/vulnerability-alerts --silent
gh api -X PUT repos/<owner>/<repo>/automated-security-fixes --silent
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

Verify with:
```bash
gh repo view <owner>/<repo> --json squashMergeAllowed,mergeCommitAllowed,rebaseMergeAllowed,deleteBranchOnMerge
```

---

## Step 5 — Labels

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

## Step 6 — Issue templates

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

Create `.github/ISSUE_TEMPLATE/config.yml`:

```yaml
blank_issues_enabled: false

contact_links:
  - name: Report a vulnerability
    url: https://github.com/<owner>/<repo>/security/advisories/new
    about: Please report security vulnerabilities privately. Do not open a public issue.
```

Commit separately:
```
ci: add general issue template
ci: add issue template config to disable blank issues and add security contact link
```

---

## Step 7 — Pull request template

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

## Step 8 — Branch ruleset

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
        "required_approving_review_count": 0,
        "dismiss_stale_reviews_on_push": true,
        "require_code_owner_review": false,
        "require_last_push_approval": false,
        "required_review_thread_resolution": true
      }
    }
  ]
}
EOF
```

No file to commit — this is a GitHub-side setting. Document it in AGENTS.md (already included in Step 1 template).

---

## Step 9 — .editorconfig

```ini
root = true

[*]
charset = utf-8
end_of_line = lf
indent_style = space
indent_size = <indent-size>
insert_final_newline = true
trim_trailing_whitespace = true

[*.{yml,yaml}]
indent_size = 2

[*.md]
trim_trailing_whitespace = false
```

Markdown gets `trim_trailing_whitespace = false` because two trailing spaces are valid
Markdown syntax for a line break.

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
```

---

## Step 10 — Dependabot

Create `.github/dependabot.yml`:

```yaml
version: 2
updates:
  - package-ecosystem: github-actions
    directory: /
    schedule:
      interval: weekly
      day: monday
```

Add further `updates` entries when the application stack is chosen (e.g. `npm`, `pip`, `cargo`).

Commit:
```
ci: add Dependabot config for GitHub Actions
```

Body:
```
Schedules weekly dependency updates on Mondays. Dependabot security
updates and vulnerability alerts are also enabled on the repository.
Add further package ecosystems when the application stack is chosen.
```

---

## Putting it all together

1. Create a setup branch: `chore/0-project-repo-setup`
2. Work through Steps 1–10 in order, committing each piece separately as shown
3. Push the branch and open a PR with the title `chore: project repository setup`
4. After merge, verify the `sync-labels` workflow passes (check Actions tab)
5. If the sync-labels workflow fails with "color must be a string", quote the offending hex colors in `labels.yml` and open a fix PR

## AI attribution reminder

Every commit message and PR description in this setup must end with:
```
Assisted-by: <agent>:<model>
```
Do NOT use `Co-Authored-By` for AI tools.
