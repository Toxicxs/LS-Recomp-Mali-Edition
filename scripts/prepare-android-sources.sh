#!/usr/bin/env bash
# Prepare pinned public source trees for a local Android build.
# This downloads source only; it does not access or package game files.
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
WORKSPACE=${NATIVE_FIVE_WORKSPACE:-"$ROOT/../native-five-build"}
UPSTREAM_SHA=2a76184f563e4b604a88bea8eeed1334e77f3220
SDK_SHA=f5337cdc947ff6d4c4196737e2c807a48f2a1fc2
PLUME_SHA=0ce184b19270e49236afbb74052a6b267494b86b
XENOS_SHA=990d03b28a27b50277ee5d8d942e1c5f873869d1

if [[ -e "$WORKSPACE" ]]; then
  printf 'Workspace already exists; refusing to overwrite it: %s\n' "$WORKSPACE" >&2
  printf 'Choose a new path with NATIVE_FIVE_WORKSPACE=/path/to/new-folder\n' >&2
  exit 1
fi

mkdir -p "$WORKSPACE"
UPSTREAM="$WORKSPACE/gtav-recomp"
SDK="$UPSTREAM/rexglue-sdk"
PLUME="$UPSTREAM/thirdparty/plume"
XENOS="$UPSTREAM/thirdparty/XenosRecomp"

clone_pin() {
  local url=$1 dest=$2 sha=$3
  printf '\n==> Cloning %s at %s\n' "$url" "$sha"
  git clone --filter=blob:none "$url" "$dest"
  git -C "$dest" checkout --detach "$sha"
  git -C "$dest" submodule update --init --recursive
}

clone_pin https://github.com/andrewnakas/gtav-recomp.git "$UPSTREAM" "$UPSTREAM_SHA"
clone_pin https://github.com/rexglue/rexglue-sdk.git "$SDK" "$SDK_SHA"
clone_pin https://github.com/renderbag/plume.git "$PLUME" "$PLUME_SHA"
clone_pin https://github.com/hedge-dev/XenosRecomp.git "$XENOS" "$XENOS_SHA"

printf '\n==> Applying upstream-maintained dependency patches\n'
git -C "$SDK" apply --check "$UPSTREAM/rexglue-sdk-gtav-linux.patch"
git -C "$SDK" apply "$UPSTREAM/rexglue-sdk-gtav-linux.patch"
git -C "$PLUME" apply --check "$UPSTREAM/plume-gtav.patch"
git -C "$PLUME" apply "$UPSTREAM/plume-gtav.patch"
git -C "$XENOS" apply --check "$UPSTREAM/xenosrecomp-gtav.patch"
git -C "$XENOS" apply "$UPSTREAM/xenosrecomp-gtav.patch"

printf '\n==> Applying Mali/Android downstream patches\n'
git -C "$UPSTREAM" apply --check "$ROOT/patches/0001-android-bc-texture-decode.patch"
git -C "$UPSTREAM" apply "$ROOT/patches/0001-android-bc-texture-decode.patch"
git -C "$UPSTREAM" apply --check "$ROOT/patches/0002-portable-android-build-environment.patch"
git -C "$UPSTREAM" apply "$ROOT/patches/0002-portable-android-build-environment.patch"

printf '\n==> Applying and validating the pinned ReXGlue Android Mali runtime fallback\n'
python3 "$ROOT/scripts/apply-android-mali-runtime-fallbacks.py" "$SDK"
python3 "$ROOT/scripts/test-android-mali-vulkan-fallback.py" \
  "$SDK/src/ui/vulkan/vulkan_device.cpp" \
  "$SDK/src/graphics/vulkan/command_processor.cpp" \
  "$SDK/src/graphics/vulkan/pipeline_cache.cpp"
python3 "$ROOT/scripts/test-android-mali-memexport-gap.py" \
  "$SDK/src/graphics/vulkan/command_processor.cpp" \
  "$SDK/src/graphics/primitive_processor.cpp" \
  "$SDK/src/graphics/pipeline/shader/spirv_translator.cpp" \
  "$SDK/include/rex/graphics/pipeline/shader/spirv_translator.h" \
  "$SDK/src/graphics/vulkan/pipeline_cache.cpp"

printf '\nSource preparation complete. No native build was started.\n'
printf 'Upstream source: %s\n' "$UPSTREAM"
printf 'SDK:             %s\n' "$SDK"
printf 'Plume:           %s\n' "$PLUME"
printf 'XenosRecomp:     %s\n' "$XENOS"
printf '\nNext: inspect the local toolchain, build host-side codegen, then cross-build the Android SDK.\n'
