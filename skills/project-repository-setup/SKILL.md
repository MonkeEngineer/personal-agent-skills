---
name: project-repository-setup
description: >
  Full professional repository setup for a new or existing project on any Git host,
  whatever the language stack and license. Full automation on GitHub; on Forgejo, Gitea
  and other hosts it creates the files and gives a checklist for the host's settings. Detects the default branch, visibility, license and
  stack from the repo, then sets up the rest. Use this skill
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

Ground rules for every step:

- **Never overwrite an existing file.** Files created by the GitHub UI (README, LICENSE,
  .gitignore) and any existing AGENTS.md, .editorconfig or workflow are extended, not replaced.
- **Only document what is enforced.** Every rule written in AGENTS.md, SECURITY.md or the
  README must match an actual repo setting or file. If nothing enforces a rule, either
  drop it or word it as a convention ("by convention", "please"). If a GitHub step is
  skipped or fails, remove the matching claims from AGENTS.md before opening the PR.

## Detect first, then ask

Before creating any file, inspect the repo and infer what you can. Ask the user only
for what cannot be inferred.

### Preflight

```bash
gh auth status
gh repo view --json nameWithOwner,description,visibility,defaultBranchRef,viewerPermission,licenseInfo
```

- If `gh auth status` fails, stop and ask the user to run `gh auth login`.
- `viewerPermission` must be `ADMIN` to change repo settings and rulesets. Otherwise do
  the file steps only, skip Steps 4 and 8, and say so in the final report.
- If there is no GitHub remote yet, ask for the `owner/repo` path (or read
  `git remote get-url origin`).
- **Platform check.** Read `git remote get-url origin`. If the host is not `github.com`
  (for example a self-hosted Forgejo, Gitea or GitLab), use **files-only mode**: skip the
  `gh` commands above and skip Steps 4, 5, 6, 7, 8 and 10, which depend on GitHub
  features (`gh`, rulesets, GitHub Actions labels sync, Dependabot). Do Steps 1, 2, 3 and 9
  and the LICENSE, then finish with "Files-only mode" below. On Forgejo, if the
  `FORGEJO_TOKEN` environment variable is set (check with `[ -n "$FORGEJO_TOKEN" ]`, never
  print it), also apply the settings through the API as described in "Forgejo API settings".
  Take the default branch from `git branch --show-current` and ask for the rest. See
  [references/hosts.md](references/hosts.md) for which hosts and setups have been tested.

### Inspect

| What | How |
| --- | --- |
| Default branch | `gh repo view --json defaultBranchRef -q .defaultBranchRef.name`. Empty repo (null): `git branch --show-current`, then ask. |
| Visibility | `gh repo view --json visibility -q .visibility` (`PUBLIC`, `PRIVATE` or `INTERNAL`). Treat anything but `PUBLIC` as private below. |
| Existing files | Check for README, LICENSE, .gitignore, AGENTS.md, .editorconfig, `.github/`. Extend what exists. |
| License | Read the LICENSE file and identify the SPDX ID from its text. Cross-check with `gh repo view --json licenseInfo`. If no LICENSE exists, or the ID is `NOASSERTION`/unclear, ask. |
| Stack | Look for the marker files listed in [references/stacks.md](references/stacks.md) (`go.mod`, `package.json`, `pyproject.toml`, `Cargo.toml`, `Dockerfile`, …). If there are none, check `.gitignore` for a language template (see "Weak hints" in that file). A weak hint is not a detection: ask the user to confirm it. |
| Name, description | From the README title, the repo description or the manifest. |

### Ask

Ask in **one message**, and only for items still unknown:

- **Project name and one-line description**
- **License** — no default. Offer MIT, Apache-2.0, MPL-2.0, GPL-3.0, AGPL-3.0 or other. If
  a LICENSE file is to be created, fetch the text with `gh api licenses/<key> --jq .body`
  and fill in the year and holder.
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
    (if yes, a CODEOWNERS file is created in Step 11, because the rule does nothing without one).
- **Stack** — only if no marker file was found. If `.gitignore` hints at a stack, ask "Looks like <stack>, correct?". "Not decided yet" is a valid answer.
- **Indent size** — default: 4 spaces globally, 2 for YAML. Stack overrides come from
  [references/stacks.md](references/stacks.md). If an `.editorconfig` exists, keep its values.
- **Security contact** — private repos only (an email or other contact for SECURITY.md)

---

## Step 1 — AGENTS.md and CLAUDE.md

Create `AGENTS.md` as the primary guidance file for AI coding assistants. `CLAUDE.md`
is a one-line redirect so Claude Code's default lookup still works. If either file
exists, add the missing sections instead of replacing it.

**AGENTS.md** must include these sections (add more as the project evolves). Fill the
branch ruleset section from the answers above and make it match what Steps 4 and 8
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

Because squash commit titles come from PR titles (see below), write PR titles in this format too.

## Branching strategy

<strategy sentence, chosen from the answer:>
- GitHub Flow: This project uses GitHub Flow: feature branches merge into `<branch>` via pull requests.
- Trunk-based: This project uses trunk-based development: short-lived branches merge into `<branch>` via pull requests, at least daily; unfinished work stays behind feature flags.
- Gitflow: This project uses Gitflow: feature branches merge into `develop` via pull requests; `release/*` branches are cut from `develop` and merged into `<branch>` (tagged); `hotfix/*` branches are cut from `<branch>` and merged back into both. `<branch>` holds released code only.
- Direct to default branch: This project is solo and private, so commits go directly to `<branch>`. There are no pull requests.
- Other: describe the user's strategy in one or two sentences.

By convention, branch names follow the format `<type>/<issue-number>-<short-description>`.
Example: `feat/12-recurring-event-checklist`.
<Gitflow only: also list `release/<version>` and `hotfix/<version>`.>

### `<branch>` ruleset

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

If a README already exists (for example from the GitHub UI), add the missing sections
and keep the rest. If not, create one.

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

On a private repo, the Security section reads: "To report a vulnerability, please
follow [SECURITY.md](SECURITY.md). Do not open a public issue."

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

Public repo:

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

Private repo (private vulnerability reporting is not available, so replace the
"Reporting a vulnerability" paragraph with the contact the user gave):

```markdown
## Reporting a vulnerability

Please do not open a public issue. Report it privately to <security contact>.
```

Commit: `docs: add SECURITY.md with vulnerability reporting policy`

---

## Step 4 — GitHub repository settings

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
final report. SECURITY.md (Step 3), the README Security section (Step 2) and the issue
template config (Step 6) already use the private-repo wording.

If a call fails (for example the plan does not support the feature), do not claim the
setting in AGENTS.md; report it as skipped.

Verify with:
```bash
gh repo view <owner>/<repo> --json squashMergeAllowed,mergeCommitAllowed,rebaseMergeAllowed,deleteBranchOnMerge
```

---

## Step 5 — Labels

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

Create `.github/ISSUE_TEMPLATE/config.yml`. Public repo (private vulnerability
reporting enabled in Step 4):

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

## Step 7 — Pull request template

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

## Step 8 — Branch ruleset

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

No file to commit — this is a GitHub-side setting. Document it in AGENTS.md (already
included in Step 1 template).

---

## Step 9 — .editorconfig

If an `.editorconfig` exists, add the missing blocks and keep the rest. Otherwise create
the stack-independent base:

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

## Step 10 — Dependabot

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

## Step 11 — Optional extras

At the end, offer these to the user as a short list. Do not create any of them unless
they say yes:

- **CONTRIBUTING.md** — how to set up, branch, commit and open a PR (link to AGENTS.md conventions)
- **CODE_OF_CONDUCT.md** — for example the Contributor Covenant
- **CODEOWNERS** (`.github/CODEOWNERS`) — **required** if the user chose CODEOWNERS review in the ruleset
- **TRADEMARKS.md** — if the project name or logo needs protecting
- **Pin GitHub Actions to commit SHAs** — replace tags such as `actions/checkout@v4` with
  the full commit SHA plus a version comment; the `github-actions` Dependabot entry keeps
  the pins updated

Commit each accepted extra separately, with a `docs:` or `ci:` Conventional Commit message.

---

## Putting it all together

1. Create a setup branch: `chore/0-project-repo-setup`. For **Direct to default branch**,
   skip the branch and commit on `<branch>` instead.
2. Work through Steps 1–10 in order, committing each piece separately as shown
3. Offer the optional extras from Step 11
4. Push the branch and open a PR with the title `chore: project repository setup`. For
   **Direct to default branch**, push `<branch>` and skip the PR and the verification below.
5. After merge, verify the `sync-labels` workflow passes (check Actions tab)
6. If the sync-labels workflow fails with "color must be a string", quote the offending hex colors in `labels.yml` and open a fix PR

## Forgejo API settings

Use this only when the remote is a Forgejo instance and `FORGEJO_TOKEN` is set. Gitea
exposes a compatible API, but it is untested here, so treat Gitea as files-only mode.

- **Base URL:** the web address of the instance, from the `origin` remote host (an
  `ssh://git@host:port/...` remote does not give the HTTP port, so ask for it, or read the
  instance's own README or compose file). API root: `<base>/api/v1`.
- **Auth:** send `Authorization: token $FORGEJO_TOKEN` (`Bearer` also works). Never echo the
  token, never write it to a file, a command line shown to the user, or a commit.
- **Token scope:** `write:repository` is the closest documented scope for repo settings and
  branch protection. A token limited to specific repositories cannot do administrative
  repository operations, so use a token that can.
- **Field names change between versions.** Before building a payload, fetch
  `<base>/swagger.v1.json` (public, no token) and check `EditRepoOption` and
  `CreateBranchProtectionOption`. The names below match Forgejo 17.

Preflight, which stops on failure:

```bash
curl -fsS -H "Authorization: token $FORGEJO_TOKEN" <base>/api/v1/repos/<owner>/<repo> | jq .permissions
```

The response must show `"permissions": {"admin": true}`. Do not call `GET /user`: a token
without the user-read scope gets a 403 there even though it can manage the repo. If the
token is rejected or the user is not an admin of the repo, fall back to the manual checklist below and say why.

1. **Repository settings** — `PATCH /repos/<owner>/<repo>` with `description`, and for any
   strategy that uses pull requests: `"default_merge_style": "squash"`,
   `"allow_squash_merge": true`, `"allow_merge_commits": false`, `"allow_rebase": false`,
   `"allow_rebase_explicit": false`, `"default_delete_branch_after_merge": true`.
2. **Branch protection** — list first with `GET /repos/<owner>/<repo>/branch_protections`,
   so the step is idempotent. Create with `POST` (body below), or update an existing rule
   with `PATCH /repos/<owner>/<repo>/branch_protections/<name>`. Never create a duplicate.

   | Strategy | Body |
   | --- | --- |
   | Direct to default branch | `{"rule_name": "<branch>", "enable_push": true}` |
   | Any strategy with pull requests | `{"rule_name": "<branch>", "enable_push": false, "required_approvals": <N>, "dismiss_stale_approvals": true}` |

   For Gitflow, create a second rule for `develop`.

Show the requests and payloads and **ask for confirmation before sending any write**.

The Forgejo docs do not say whether a protected branch still blocks force pushes and
deletion while direct push is enabled, and the API has no force-push field in version 17.
Tested on Forgejo 17.0.3 with `enable_push: true`: both are rejected by the server
("protected from force push", "protected from deletion"). On another version, re-check
with a throwaway rule (for example `tmp-protect-test`) and a throwaway branch matching it,
never on the real branch, then delete the rule and the branch. Do not state in AGENTS.md
that force pushes are blocked on a version you have not checked.

If any call fails, skip it, report it with the HTTP status, and leave the matching item in
the manual checklist below.

## Files-only mode

For a non-GitHub host (see "Platform check"), remove every claim about skipped GitHub
features from AGENTS.md (labels workflow, issue and PR templates, ruleset, squash-only
merge). Then end with this checklist for the user to apply in the host's UI, leaving out
what the Forgejo API step already did. On Forgejo or Gitea, branch protection is under
Settings → Branches:

- [ ] Set the repository description
- [ ] Protect `<branch>`: block force pushes and branch deletion; for any strategy except
      Direct to default branch, also require pull requests
- [ ] Set the merge style to squash, if pull requests are used
- [ ] Add CI and dependency updates separately (for example Forgejo Actions, Renovate)

Do not claim in AGENTS.md or the README that these are enforced until the user confirms.

## Final report

Finish with a checklist, for example:

```markdown
### Created
- [x] AGENTS.md, CLAUDE.md
- [x] ...
### Configured on GitHub
- [x] Squash-only merge, delete branch on merge
- [x] Ruleset `<branch>` (<N> approvals) — created / updated
### Skipped
- [ ] Private vulnerability reporting — private repo
- [ ] Stack-specific .editorconfig and Dependabot entries — no stack chosen yet
### Follow-ups
- [ ] Add required status checks once CI exists
### Pull request
<PR link>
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
