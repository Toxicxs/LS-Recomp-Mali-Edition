#!/usr/bin/env bash
# Source-only compatibility audit for the Mali downstream patches against the exact
# upstream Android v0.5.0 APK source revision. No game files are read or produced.
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
UPSTREAM_SHA=51d0fea
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
SRC="$TMP/gtav-recomp"

echo "==> Clone upstream Android release source at $UPSTREAM_SHA"
git clone --filter=blob:none https://github.com/andrewnakas/gtav-recomp.git "$SRC"
git -C "$SRC" checkout --detach "$UPSTREAM_SHA"
ACTUAL=$(git -C "$SRC" rev-parse --short=7 HEAD)
[[ "$ACTUAL" == "$UPSTREAM_SHA" ]] || { echo "Wrong upstream revision: $ACTUAL"; exit 2; }

echo "==> Check Mali BC decode patch"
git -C "$SRC" apply --check "$ROOT/patches/0001-android-bc-texture-decode.patch"
git -C "$SRC" apply "$ROOT/patches/0001-android-bc-texture-decode.patch"

echo "==> Check portable Android environment patch"
git -C "$SRC" apply --check "$ROOT/patches/0002-portable-android-build-environment.patch"
git -C "$SRC" apply "$ROOT/patches/0002-portable-android-build-environment.patch"

echo "PASS: both downstream patches apply cleanly to upstream $UPSTREAM_SHA."
echo "This is a source compatibility check only; no native compilation or game-data processing occurred."
