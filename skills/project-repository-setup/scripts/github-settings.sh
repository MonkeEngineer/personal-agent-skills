#!/usr/bin/env bash
# Apply the GitHub repository settings from github.md G1. Dry run unless --apply is given.
set -euo pipefail

usage() { echo "Usage: github-settings.sh OWNER/REPO --visibility public|private [--apply]" >&2; exit 2; }

slug=${1:-}; [ -n "$slug" ] || usage; shift
visibility="" apply=0
while [ $# -gt 0 ]; do
  case "$1" in
    --visibility) visibility=${2:-}; shift 2 ;;
    --apply) apply=1; shift ;;
    *) usage ;;
  esac
done
[[ "$slug" =~ ^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$ ]] || usage
case "$visibility" in public|private) ;; *) usage ;; esac

run() { # description, then the command
  local desc=$1; shift
  if [ "$apply" = 1 ]; then echo "apply: $desc"; "$@"; else echo "would: $desc"; fi
}

echo "Current merge settings:"
gh repo view "$slug" --json squashMergeAllowed,mergeCommitAllowed,rebaseMergeAllowed,deleteBranchOnMerge

run "enable Dependabot alerts" gh api -X PUT "repos/$slug/vulnerability-alerts" --silent
run "enable Dependabot security updates" gh api -X PUT "repos/$slug/automated-security-fixes" --silent
if [ "$visibility" = public ]; then
  run "enable private vulnerability reporting" gh api -X PUT "repos/$slug/private-vulnerability-reporting"
else
  echo "skip: private vulnerability reporting (private repo)"
fi
run "squash merge only, delete branch on merge" gh api -X PATCH "repos/$slug" \
  --field allow_squash_merge=true --field allow_merge_commit=false --field allow_rebase_merge=false \
  --field squash_merge_commit_title=PR_TITLE --field squash_merge_commit_message=PR_BODY \
  --field delete_branch_on_merge=true

[ "$apply" = 1 ] || echo "Dry run. Re-run with --apply after the user confirms."
