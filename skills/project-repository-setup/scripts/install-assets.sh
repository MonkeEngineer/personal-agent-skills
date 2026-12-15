#!/usr/bin/env bash
# Copy the template files from assets/ into a repository, filling in the placeholders.
# Never overwrites an existing file. Run with --dry-run to see what would be copied.
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: install-assets.sh --platform github|forgejo --target DIR --branch BRANCH
         [--owner OWNER --repo REPO] [--visibility public|private] [--indent N]
         [--direct] [--dry-run]

  --platform    github copies .editorconfig and the .github files; forgejo copies .editorconfig only
  --target      the repository directory
  --owner/--repo  required for github with --visibility public (issue template contact link)
  --visibility  default private
  --indent      default 4
  --direct      "Direct to default branch": skip the pull request template
USAGE
  exit "${1:-2}"
}

platform="" target="" branch="" owner="" repo="" visibility=private indent=4 direct=0 dry=0
while [ $# -gt 0 ]; do
  case "$1" in
    --platform) platform=${2:-}; shift 2 ;;
    --target) target=${2:-}; shift 2 ;;
    --branch) branch=${2:-}; shift 2 ;;
    --owner) owner=${2:-}; shift 2 ;;
    --repo) repo=${2:-}; shift 2 ;;
    --visibility) visibility=${2:-}; shift 2 ;;
    --indent) indent=${2:-}; shift 2 ;;
    --direct) direct=1; shift ;;
    --dry-run) dry=1; shift ;;
    -h|--help) usage 0 ;;
    *) echo "unknown argument: $1" >&2; usage ;;
  esac
done

[ -n "$platform" ] && [ -n "$target" ] && [ -n "$branch" ] || usage
[ -d "$target" ] || { echo "target is not a directory: $target" >&2; exit 1; }
case "$platform" in github|forgejo) ;; *) echo "platform must be github or forgejo" >&2; exit 1 ;; esac
case "$visibility" in public|private) ;; *) echo "visibility must be public or private" >&2; exit 1 ;; esac
safe='^[A-Za-z0-9._/-]+$'
for v in "$branch" "$owner" "$repo"; do
  [ -z "$v" ] || [[ "$v" =~ $safe ]] || { echo "unsafe value: $v" >&2; exit 1; }
done
[[ "$indent" =~ ^[0-9]+$ ]] || { echo "indent must be a number" >&2; exit 1; }
if [ "$platform" = github ] && [ "$visibility" = public ] && { [ -z "$owner" ] || [ -z "$repo" ]; }; then
  echo "--owner and --repo are required for a public GitHub repo" >&2; exit 1
fi

here=$(cd "$(dirname "$0")/.." && pwd)
assets="$here/assets"

install_file() { # source dest-relative
  local src=$1 dest="$target/$2"
  if [ -e "$dest" ]; then echo "skip   $2 (exists)"; return; fi
  if [ "$dry" = 1 ]; then echo "would  $2"; return; fi
  mkdir -p "$(dirname "$dest")"
  sed -e "s|__BRANCH__|$branch|g" -e "s|__OWNER__|$owner|g" -e "s|__REPO__|$repo|g" \
      -e "s|__INDENT__|$indent|g" "$src" > "$dest"
  echo "wrote  $2"
}

install_file "$assets/editorconfig" .editorconfig
if [ "$platform" = github ]; then
  install_file "$assets/github/labels.yml" .github/labels.yml
  install_file "$assets/github/workflows/sync-labels.yml" .github/workflows/sync-labels.yml
  install_file "$assets/github/ISSUE_TEMPLATE/general.md" .github/ISSUE_TEMPLATE/general.md
  install_file "$assets/github/ISSUE_TEMPLATE/config.$visibility.yml" .github/ISSUE_TEMPLATE/config.yml
  [ "$direct" = 1 ] || install_file "$assets/github/PULL_REQUEST_TEMPLATE.md" .github/PULL_REQUEST_TEMPLATE.md
  install_file "$assets/github/dependabot.yml" .github/dependabot.yml
fi
