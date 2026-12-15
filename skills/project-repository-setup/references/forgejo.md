# Forgejo, Gitea and other hosts

Read this file when the remote host is not `github.com`. It adds the non-GitHub parts to
the shared workflow in [SKILL.md](../SKILL.md). The GitHub-only features (`gh`, rulesets, the
labels workflow, issue and PR templates, Dependabot) do not apply here, so none of those
files are created.

- **Forgejo** with `FORGEJO_TOKEN` set: files, plus settings applied through the API.
- **Forgejo without a token**, **Gitea**, **GitLab** and others: files only, plus a manual
  checklist for the host's settings. The Gitea API is compatible with Forgejo's but is
  untested here, so treat Gitea as files-only.

Check for the token with `[ -n "$FORGEJO_TOKEN" ]`. Never print it.

## Files

Copy `.editorconfig` with `scripts/install-assets.sh --platform forgejo --target <repo-dir> --branch <branch> --indent <N>`
(it skips an existing file). No other template files apply to these hosts.

## Detect

- Default branch: `git branch --show-current` (the repo may be empty), then ask.
- Visibility, license, name: ask, or on Forgejo with a token read `private` and
  `description` from `GET /repos/<owner>/<repo>`.
- If a LICENSE file is to be created, write the text for the chosen SPDX ID and fill in
  the year and holder.

## AGENTS.md sections

Use the "Branching strategy" sentences from SKILL.md and leave out the GitHub-only sections
(ruleset details, labels workflow, issue and PR templates, squash-only merge). Add:

- For strategies with pull requests: "Open pull requests against `<branch>`."
- For **Direct to default branch**: no pull request wording.
- Only claim force-push and deletion protection after the user has confirmed it, or after you
  have tested it (see "Forgejo API settings").
- Only claim a merge style or review rule if it was applied through the API or confirmed by
  the user.

## Security wording

Use the shared contact wording from SKILL.md for the README and SECURITY.md. There is no
GitHub-style private reporting form.

---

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

Both steps are done by `scripts/forgejo-apply.sh <base> <owner>/<repo> <branch> --mode direct|pr [--approvals N] [--apply]`.
It runs the preflight above, then:

1. **Repository settings** (`--mode pr` only) — `PATCH /repos/<owner>/<repo>` with squash-only
   merge and branch deletion on merge. The description is not touched; set it separately
   if the user wants a new one.
2. **Branch protection** — lists existing rules, then creates one with `POST` or updates it
   with `PATCH /repos/<owner>/<repo>/branch_protections/<name>`, never a duplicate. The
   payloads are `assets/forgejo/branch-protection.direct.json` (`enable_push: true`) and
   `branch-protection.pr.json` (`enable_push: false`, required approvals, stale approvals
   dismissed). For Gitflow, run it again for `develop`.

The script needs `FORGEJO_TOKEN` in the environment and never prints it. Without `--apply` it
only reads, and prints the requests it would send.

Show the user the dry-run output and **ask for confirmation before re-running with `--apply`**.

The Forgejo docs do not say whether a protected branch still blocks force pushes and
deletion while direct push is enabled, and the API has no force-push field in version 17.
Tested on Forgejo 17.0.3 with `enable_push: true`: both are rejected by the server
("protected from force push", "protected from deletion"). On another version, re-check
with a throwaway rule (for example `tmp-protect-test`) and a throwaway branch matching it,
never on the real branch, then delete the rule and the branch. Do not state in AGENTS.md
that force pushes are blocked on a version you have not checked.

If any call fails, skip it, report it with the HTTP status, and leave the matching item in
the manual checklist below.

---

## Files-only mode and manual checklist

For a non-GitHub host, remove every claim about skipped GitHub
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

## Delivery

- **Direct to default branch:** push `<branch>`. There is no PR.
- **Strategies with pull requests:** push the setup branch and give the user the URL to open
  the pull request in the host's UI, titled `chore: project repository setup`.

## Final report items

```markdown
### Configured on Forgejo
- [x] Branch protection rule `<branch>` — created / updated
### Manual (left to the user)
- [ ] Anything from the checklist above that the API step did not do
```

---

## Tested hosts and setups

What the skill has been run against, so you know which paths are verified.

| Host | Mode | Status |
| --- | --- | --- |
| GitHub | Full setup (`gh`, rulesets, labels, Dependabot) | Primary path |
| Forgejo 17.0.3 | Files plus API settings with `FORGEJO_TOKEN` | Tested, see below |
| Gitea | Files-only mode | Untested; the API is compatible with Forgejo's but not verified |
| GitLab and others | Files-only mode | Untested |

## Tested: solo private docs repo on Forgejo, direct to default branch

Repository: a private notes and drafts repo with no code, one owner, nothing published
from `main`. Strategy chosen: **Direct to default branch**.

What was applied:

- Files: `README.md` and `AGENTS.md` (no PR template, no issue templates, no labels workflow).
- Branch protection through the API: `POST /repos/<owner>/<repo>/branch_protections` with
  `{"rule_name": "main", "enable_push": true}`. The existing repository description was kept.

What was verified on a throwaway rule and branch, then removed:

- A normal push to the protected branch is accepted.
- A force push is rejected: `protected from force push`.
- Branch deletion is rejected: `protected from deletion`.

Findings to remember:

- `GET /user` returns 403 for a token without the user-read scope, even though the token can
  manage the repository. Preflight with `GET /repos/<owner>/<repo>` and check
  `permissions.admin`.
- The Forgejo docs and API spec do not say that force pushes stay blocked when direct push is
  enabled. It was true on 17.0.3; re-test on other versions before documenting it as enforced.
- Field names come from the instance's own `<base>/swagger.v1.json`, which is public.

