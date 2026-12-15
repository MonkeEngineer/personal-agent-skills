#!/usr/bin/env bash
# Apply repository settings and branch protection on Forgejo (forgejo.md). Dry run unless --apply.
# Needs FORGEJO_TOKEN in the environment. The token is never printed or passed on a command line.
set -euo pipefail

usage() {
  cat >&2 <<'USAGE'
Usage: forgejo-apply.sh BASE_URL OWNER/REPO BRANCH --mode direct|pr [--approvals N] [--apply]
  BASE_URL   for example http://localhost:3000
  --mode     direct: protect against force push and deletion, pushes allowed
             pr:     also require pull requests and set squash-only merge
USAGE
  exit 2
}

[ -n "${FORGEJO_TOKEN:-}" ] || { echo "FORGEJO_TOKEN is not set" >&2; exit 1; }
base=${1:-}; slug=${2:-}; branch=${3:-}; [ -n "$base" ] && [ -n "$slug" ] && [ -n "$branch" ] || usage; shift 3
mode="" approvals=0 apply=0
while [ $# -gt 0 ]; do
  case "$1" in
    --mode) mode=${2:-}; shift 2 ;;
    --approvals) approvals=${2:-}; shift 2 ;;
    --apply) apply=1; shift ;;
    *) usage ;;
  esac
done
case "$mode" in direct|pr) ;; *) usage ;; esac
[[ "$slug" =~ ^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$ ]] || usage
[[ "$branch" =~ ^[A-Za-z0-9._/-]+$ ]] || usage
[[ "$approvals" =~ ^[0-9]+$ ]] || usage
[[ "$base" =~ ^https?://[A-Za-z0-9.:_-]+(/[A-Za-z0-9._/-]*)?$ ]] || usage
api="${base%/}/api/v1/repos/$slug"

# The token goes in through a config on a file descriptor, so it never shows in `ps`.
call() { curl -fsS --config <(printf 'header = "Authorization: token %s"\n' "$FORGEJO_TOKEN") "$@"; }

echo "Preflight: repository access"
perm=$(call "$api" | jq -c .permissions)
echo "permissions: $perm"
[ "$(echo "$perm" | jq .admin)" = true ] || { echo "token user is not an admin of the repository" >&2; exit 1; }

here=$(cd "$(dirname "$0")/.." && pwd)
payload=$(sed -e "s|__BRANCH__|$branch|g" -e "s|__APPROVALS__|$approvals|g" "$here/assets/forgejo/branch-protection.$mode.json")
echo "$payload" | jq . >/dev/null

if [ "$mode" = pr ]; then
  settings='{"default_merge_style":"squash","allow_squash_merge":true,"allow_merge_commits":false,"allow_rebase":false,"allow_rebase_explicit":false,"default_delete_branch_after_merge":true}'
  echo "PATCH $api"; echo "$settings"
  [ "$apply" = 1 ] && { call -X PATCH -H 'Content-Type: application/json' -d "$settings" "$api" >/dev/null && echo "done"; }
fi

if call "$api/branch_protections" | jq -e --arg b "$branch" 'any(.[]; .rule_name == $b)' >/dev/null; then
  method=PATCH; url="$api/branch_protections/$branch"; echo "Rule '$branch' exists: will update."
else
  method=POST; url="$api/branch_protections"; echo "No rule named '$branch': will create."
fi
echo "$method $url"; echo "$payload"
if [ "$apply" = 1 ]; then
  call -X "$method" -H 'Content-Type: application/json' -d "$payload" "$url" >/dev/null && echo "done"
else
  echo "Dry run. Re-run with --apply after the user confirms."
fi
