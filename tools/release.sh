#!/usr/bin/env bash
# Release a new version of the template: create a GitHub release, and with it
# the version tag, at the tip of main on GitHub.
#
# usage: tools/release.sh <major|minor|patch|X.Y.Z> [--pre] [--dry-run] [--skip-ci-check]
#
#   major, minor, patch  bump the latest release (v1.2.3 -> v2.0.0, v1.3.0, v1.2.4)
#   X.Y.Z or X.Y.ZrcN    release exactly this version
#   --pre                make it a release candidate (v1.3.0rc1, then rc2, ...).
#                        Projects do not get release candidates unless asked:
#                        copier update --vcs-ref v1.3.0rc1
#   --dry-run            run the checks and show what would be released
#   --skip-ci-check      release even if Template CI has not passed on the commit
#
# Checks first that main is clean and pushed, and that Template CI passed on
# it. Use a major version for changes that need manual work in projects.
set -euo pipefail

usage() {  # print the comment block at the top of this file, and stop
  sed -n '2,/^set -e/p' "$0" | sed '$d; s/^# \{0,1\}//'
  exit 0
}

die() {
  echo "error: $*" >&2
  exit 1
}

kind="" pre=false dry_run=false check_ci=true
for arg in "$@"; do
  case $arg in
    --pre) pre=true ;;
    --dry-run) dry_run=true ;;
    --skip-ci-check) check_ci=false ;;
    -h|--help) usage ;;
    -*) die "unknown option $arg" ;;
    *) [ -z "$kind" ] || die "give one version or bump kind"; kind=$arg ;;
  esac
done
[ -n "$kind" ] || die "give major, minor, patch or a version (see --help)"

cd "$(git rev-parse --show-toplevel)"
[ -f copier.yml ] || die "run this in the template repository"
[ "$(git branch --show-current)" = main ] || die "not on main"
[ -z "$(git status --porcelain)" ] || die "the working tree is not clean"

git fetch --quiet --tags origin main
sha=$(git rev-parse HEAD)
[ "$sha" = "$(git rev-parse origin/main)" ] ||
  die "main and origin/main differ: push (or pull) first"

# The latest final release, from tags of the form vX.Y.Z.
latest=$(git tag --list 'v*' | grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' |
         sed 's/^v//' | sort -t. -k1,1n -k2,2n -k3,3n | tail -1 || true)
latest=${latest:-0.0.0}
IFS=. read -r major minor patch <<< "$latest"

case $kind in
  major) version="$((major + 1)).0.0" ;;
  minor) version="$major.$((minor + 1)).0" ;;
  patch) version="$major.$minor.$((patch + 1))" ;;
  *)
    version=${kind#v}
    echo "$version" | grep -qE '^[0-9]+\.[0-9]+\.[0-9]+(rc[0-9]+)?$' ||
      die "$kind is not a version like 1.2.3 or 1.2.3rc1"
    ;;
esac
if $pre && [[ "$version" != *rc* ]]; then
  last_rc=$(git tag --list "v${version}rc*" | sed "s/^v${version}rc//" |
            grep -E '^[0-9]+$' | sort -n | tail -1 || true)
  version="${version}rc$(( ${last_rc:-0} + 1 ))"
fi
tag="v$version"
git rev-parse -q --verify "refs/tags/$tag" >/dev/null && die "$tag exists already"

if $check_ci; then
  ci=$(gh run list --workflow template-ci.yml --commit "$sha" --limit 1 \
         --json status,conclusion --jq '.[0] | "\(.status) \(.conclusion)"' || true)
  [ "$ci" = "completed success" ] ||
    die "Template CI has not passed on $(git rev-parse --short HEAD) (${ci:-no run}); wait for it, or use --skip-ci-check"
fi

if [[ "$version" == *rc* ]]; then flag=--prerelease; else flag=--latest; fi
repo=$(gh repo view --json nameWithOwner --jq .nameWithOwner 2>/dev/null || git remote get-url origin)
echo "Latest release: v$latest"
echo "New release:    $tag on $repo at $(git log -1 --format='%h %s')"
if $dry_run; then
  echo "(dry run) gh release create $tag --target $sha --title $tag --generate-notes $flag"
  exit 0
fi
read -r -p "Create release $tag? [y/N] " answer
[ "$answer" = y ] || [ "$answer" = Y ] || die "cancelled"
gh release create "$tag" --target "$sha" --title "$tag" --generate-notes "$flag"
echo "Released $tag. Projects pick it up at their next weekly template update."
