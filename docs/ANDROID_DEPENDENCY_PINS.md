# Android dependency pins and build inputs

Audit date: 2026-12-09

This inventory is based on the primary upstream repository's Android notes and its
`docs/HANDOFF_WINDOWS_MAC.md` dependency table. These are exact source revisions to
reproduce the reviewed upstream build, not a claim that the full Android build has passed.

## Primary source

| Component | Repository | Revision | License |
|---|---|---|---|
| Recompilation project | https://github.com/andrewnakas/gtav-recomp | `2a76184f563e4b604a88bea8eeed1334e77f3220` | GPL-3.0 |

## Direct build dependencies

| Component | Repository | Exact revision | License observed |
|---|---|---|---|
| ReXGlue SDK | https://github.com/rexglue/rexglue-sdk | `f5337cdc947ff6d4c4196737e2c807a48f2a1fc2` (v0.10.0) | BSD-style 3-clause |
| Plume renderer backend | https://github.com/renderbag/plume | `0ce184b19270e49236afbb74052a6b267494b86b` | MIT |
| XenosRecomp | https://github.com/hedge-dev/XenosRecomp | `990d03b28a27b50277ee5d8d942e1c5f873869d1` | MIT |

The primary repository carries downstream patches for these dependencies:
- `rexglue-sdk-gtav-linux.patch`
- `plume-gtav.patch`
- `xenosrecomp-gtav.patch`

The SDK, Plume, and XenosRecomp repositories contain recursive submodules. A reproducible
checkout must use `git submodule update --init --recursive` at the pinned parent commit.
Do not replace pinned revisions with the latest default branch. Preserve each dependency's
license and third-party notices; the parent license does not override submodule licenses.

## Reproducible source preparation

Run `bash scripts/prepare-android-sources.sh` from this repository to create a separate sibling workspace containing the pinned primary source and three pinned dependency trees, initialize their recursive submodules, and apply both upstream-maintained and downstream Android patches. The script refuses to overwrite an existing workspace. It downloads source only and does not access game files. It does not compile anything; host-side codegen and the Android SDK still need separate build steps.

## Android toolchain inputs observed upstream

- Android ABI: `arm64-v8a`
- Native Android API target in upstream scripts: API 30
- NDK toolchain: r29, version `29.0.14206865` (from the upstream Android handoff); CMake's Android toolchain file
- Build system: CMake + Ninja
- Language standard: C++23
- Java: 17 for APK packaging
- Upstream APK script expects Android platform/build-tools 36.0.0.
- Upstream native build scripts source `~/android-tools/env.sh`; this machine-local dependency
  must be replaced with explicit environment variables before CI use.
- Upstream native scripts request `-march=armv8.2-a+lse+rcpc+dotprod`. Do not change or assume
  these CPU features are safe until the target SoC's CPU feature set is independently verified.

## Patches maintained by this downstream project

- `patches/0001-android-bc-texture-decode.patch` enables the upstream BC1-BC5 CPU decode path
  on Android. It changes only the platform guard around the existing decoder. It does not add
  a BC7 decoder, transcode BC data to ASTC, or establish visual correctness/performance.
- `patches/0002-portable-android-build-environment.patch` replaces the maintainer-local
  `~/android-tools/env.sh` dependency with explicit Android SDK/NDK environment variables,
  defaults to the pinned NDK r29 directory, makes the debug keystore path configurable, and
  prevents Java compilation errors from being swallowed during APK packaging.
- `scripts/apply-android-mali-runtime-fallbacks.py` applies a narrow fallback to the pinned
  ReXGlue v0.10.0 source: Android may initialize without `vertexPipelineStoresAndAtomics`,
  but the feature bit is never spoofed. Vertex memory-export draws remain blocked because the
  pinned primitive scheduler does not select the translator's compute-shader mode and the
  Vulkan command processor does not dispatch it. Source-preparation and CI tests audit this
  boundary so the guard is not removed prematurely.

Both downstream patches are applied in numeric order. The CI workflow also checks that the three upstream-maintained dependency patches apply to their exact SDK, Plume, and XenosRecomp revisions. The full patch-validation workflow passed on 2026-12-09. A clean patch check is not a native compile; Android SDK compilation and device texture validation remain.

## Clip-distance audit

A text search of the pinned primary repository's tracked renderer sources and its pinned
Plume/ReXGlue downstream patch files found no explicit `shaderClipDistance`,
`clipDistance`, or `VK_CLIP_DISTANCE` use. This suggests the diagnostic's missing
clipDistance feature is not an obvious direct game-renderer dependency. It is not a complete
proof: Vulkan backend internals and runtime pipeline creation still need review and device
validation before treating the feature as irrelevant.

## Next build gates

1. Verify this Android BC fallback patch against the pinned primary source.
2. Review Plume's Vulkan feature negotiation and format support, including behavior when
   clip-distance is unavailable.
3. Make the SDK/dependency bootstrap and Android environment setup reproducible.
4. Build the SDK independently, then configure/build the native ARM64 target.
5. Keep game-generated outputs and player data local; do not upload them as CI artifacts.
