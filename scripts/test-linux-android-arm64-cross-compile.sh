#!/usr/bin/env bash
# Proves that a Linux host NDK toolchain can compile and link a tiny Android ARM64
# shared library using the same target and CPU flags as upstream GTA V v0.5.0.
# This test intentionally contains no GTA V code, game assets, generated sources,
# proprietary files, credentials, or network uploads.
set -euo pipefail

if [[ -z "${ANDROID_NDK_ROOT:-}" ]]; then
  echo "ERROR: ANDROID_NDK_ROOT must point to an installed Android NDK." >&2
  exit 2
fi

TOOLCHAIN="$ANDROID_NDK_ROOT/toolchains/llvm/prebuilt/linux-x86_64/bin"
CLANG="$TOOLCHAIN/clang++"
LLD="$TOOLCHAIN/ld.lld"
READELF="$TOOLCHAIN/llvm-readelf"

for tool in "$CLANG" "$LLD" "$READELF"; do
  [[ -x "$tool" ]] || { echo "ERROR: required NDK tool missing: $tool" >&2; exit 2; }
done

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

cat > "$WORK/cross_compile_probe.cpp" <<'CPP'
extern "C" __attribute__((visibility("default")))
int mali_cross_compile_probe(int value) {
    return (value * 17) + 5;
}
CPP

echo "==> Compiling synthetic C++ for Android API 30 / AArch64"
"$CLANG" \
  --target=aarch64-linux-android30 \
  -nostdinc++ -nostdlibinc -fPIC \
  -fno-semantic-interposition -fno-stack-protector \
  -O2 -std=gnu++23 \
  -march=armv8.2-a+lse+rcpc+dotprod \
  -fno-exceptions -fno-rtti -fno-threadsafe-statics -fno-math-errno \
  -DREX_FP_SINGLE_MODE -Werror \
  -c "$WORK/cross_compile_probe.cpp" \
  -o "$WORK/cross_compile_probe.o"

echo "==> Linking synthetic Android shared library with LLD"
"$LLD" -shared -soname libmali_cross_compile_probe.so \
  --no-undefined -z relro -z now -z noexecstack -z max-page-size=16384 \
  --hash-style=gnu -o "$WORK/libmali_cross_compile_probe.so" \
  "$WORK/cross_compile_probe.o"

echo "==> Verifying ELF architecture, SONAME and exported probe symbol"
HEADER="$("$READELF" -h "$WORK/libmali_cross_compile_probe.so")"
DYNAMIC="$("$READELF" -d "$WORK/libmali_cross_compile_probe.so")"
SYMBOLS="$("$READELF" -Ws "$WORK/libmali_cross_compile_probe.so")"

grep -Eq 'Machine:[[:space:]]+AArch64' <<< "$HEADER"
grep -Fq 'Library soname: [libmali_cross_compile_probe.so]' <<< "$DYNAMIC"
grep -Fq 'mali_cross_compile_probe' <<< "$SYMBOLS"

echo "PASS: Linux NDK Clang + LLD produced a valid Android AArch64 shared library."
echo "Scope: toolchain smoke test only; no game code or Mali runtime compatibility tested."
