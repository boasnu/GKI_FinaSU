#!/usr/bin/env bash
# Run inside the repo-synced kernel/common checkout, before device patches.
set -euo pipefail
fail() { echo "::error::K90 Google ACK: $*" >&2; exit 1; }
[[ ${SOURCE_COMMIT:-} =~ ^[0-9a-f]{40}$ ]] || fail 'invalid source_commit'
[[ -e .git && -z $(git status --porcelain) ]] || fail 'expected a clean common checkout'
url=https://android.googlesource.com/kernel/common
branch=android15-6.6-lts
# Pin the branch tip once. repo init uses depth=1; deepen both sides as needed.
git fetch --no-tags --depth=1 "$url" "refs/heads/$branch"
tip=$(git rev-parse --verify 'FETCH_HEAD^{commit}')
echo "K90 base=$SOURCE_COMMIT $branch=$tip"
for depth in 256 2048 8192; do
  git fetch --no-tags --depth="$depth" "$url" "$tip" "$SOURCE_COMMIT"
  if git merge-base "$SOURCE_COMMIT" "$tip" >/dev/null; then break; fi
done
git merge-base "$SOURCE_COMMIT" "$tip" >/dev/null || fail 'no common ancestor within fetch limit'
git checkout --detach "$SOURCE_COMMIT"
if ! git -c user.name='K90 build' -c user.email='k90@localhost' merge --no-ff --no-edit "$tip"; then
  git diff --name-only --diff-filter=U
  fail 'merge failed; stopping without resetting the checkout'
fi
grep -qx 'VERSION = 6' Makefile && grep -qx 'PATCHLEVEL = 6' Makefile &&
  grep -Eq '^SUBLEVEL = [0-9]+$' Makefile || fail 'expected Linux 6.6.x'
result=$(git rev-parse HEAD)
echo "SOURCE_COMMIT=$result" >> "$GITHUB_ENV"
echo "K90 ACK: base=$SOURCE_COMMIT, $branch=$tip, result=$result" | tee -a "$GITHUB_STEP_SUMMARY"
