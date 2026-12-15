#!/usr/bin/env bash
# Create or update the branch ruleset (github.md G5). Dry run unless --apply is given.
set -euo pipefail

usage() {
  echo "Usage: github-ruleset.sh OWNER/REPO BRANCH [--approvals N] [--code-owner] [--direct] [--apply]" >&2
  exit 2
}

slug=${1:-}; branch=${2:-}; [ -n "$slug" ] && [ -n "$branch" ] || usage; shift 2
approvals=0 code_owner=false direct=0 apply=0
while [ $# -gt 0 ]; do
  case "$1" in
    --approvals) approvals=${2:-}; shift 2 ;;
    --code-owner) code_owner=true; shift ;;
    --direct) direct=1; shift ;;
    --apply) apply=1; shift ;;
    *) usage ;;
  esac
done
[[ "$slug" =~ ^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$ ]] || usage
[[ "$branch" =~ ^[A-Za-z0-9._/-]+$ ]] || usage
[[ "$approvals" =~ ^[0-9]+$ ]] || usage

here=$(cd "$(dirname "$0")/.." && pwd)
tpl="$here/assets/github/ruleset.json"
[ "$direct" = 1 ] && tpl="$here/assets/github/ruleset.direct.json"
payload=$(sed -e "s|__BRANCH__|$branch|g" -e "s|__APPROVALS__|$approvals|g" -e "s|__CODE_OWNER__|$code_owner|g" "$tpl")
echo "$payload" | jq . >/dev/null   # fail early on invalid JSON

id=$(gh api "repos/$slug/rulesets" --jq ".[] | select(.name == \"$branch\") | .id" | head -n1)
if [ -n "$id" ]; then
  method=PUT; path="repos/$slug/rulesets/$id"; echo "Ruleset '$branch' exists (id $id): will update."
else
  method=POST; path="repos/$slug/rulesets"; echo "No ruleset named '$branch': will create."
fi
echo "$method $path"; echo "$payload"

if [ "$apply" = 1 ]; then
  echo "$payload" | gh api -X "$method" "$path" --input - >/dev/null && echo "done"
else
  echo "Dry run. Re-run with --apply after the user confirms."
fi
