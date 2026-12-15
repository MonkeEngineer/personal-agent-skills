# Hosts and tested setups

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
