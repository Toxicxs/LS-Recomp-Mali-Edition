# Android ARM64 build-stage map

Audit baseline: 2026-12-09

## Pinned upstream revisions reviewed

These are review references, not copied source trees:

| Role | Repository | Reviewed commit | License metadata |
|---|---|---|---|
| Primary Android/recompilation base | https://github.com/andrewnakas/gtav-recomp | `2a76184f563e4b604a88bea8eeed1334e77f3220` | GPL-3.0 |
| Android/Mali research reference | https://github.com/prollynotzjay/ZMOD-Liberty | `8c60674735e483740986374e07ff3542ba7d41be` (`mali-dimensity-8400`) | GPL-3.0 |
| Android UI/input reference | https://github.com/XHYN-PH/XHYN-IV-recomp | `025986db1a24aec73ebccc60aac4c235fd820da4` | GPL-3.0 |

The primary source is the only planned foundation for game-specific runtime and renderer code. The other projects are reference material only. Their engines/renderers are for a different game and are not drop-in replacements. Review each dependency's own license before any code is adapted.

## Verified primary Android files

- `tools/android/build_sdk.sh` — configures, builds, and installs the Android ReXGlue SDK.
- `tools/android/build_game.sh` — configures and builds the Android native target.
- `tools/android/make_spirv.sh` — translates the user's local shader cache.
- `tools/android/build_apk.sh` — packages the Android application.
- `tools/android/make_shell.sh` — prepares the public shell layout and checks that game functions are not embedded in the shell.
- `tools/android/build_llvm.sh` — optional on-device LLVM toolchain build; high memory cost.
- `tools/android/app/AndroidManifest.xml` and `tools/android/app/java/` — Android app manifest and Java activities.

## Build stages and current blockers

### Stage A — Source preparation (bootstrap script prepared; not yet run)

The primary repository's Android scripts expect a local `rexglue-sdk/` checkout and a host-side SDK/codegen tool. The root source tree does not include a `.gitmodules` file or a checked-in `rexglue-sdk/` directory. Exact dependency revisions, observed licenses, and upstream patch files are recorded in [ANDROID_DEPENDENCY_PINS.md](ANDROID_DEPENDENCY_PINS.md).

The script `scripts/prepare-android-sources.sh` creates an isolated sibling workspace, checks out the pinned primary/dependency revisions, initializes recursive submodules, and applies the upstream and downstream patches. It is syntax-checked in CI but has not yet been executed end-to-end. The source preparation stage is not complete until that script succeeds on a clean Linux workspace and the host-side codegen tool is built.

### Stage B — Android SDK cross-build

Script: `tools/android/build_sdk.sh`

Observed configuration:
- Android ABI: `arm64-v8a`
- Android API level: 30
- Android NDK: script reads `ANDROID_NDK_HOME`
- C++ standard: C++23
- CPU flags: ARMv8.2-A plus LSE/RCPC/dot-product features
- CMake generator: Ninja

**CI blocker:** script sources `~/android-tools/env.sh`, a machine-local file. A hosted workflow cannot run it unchanged. First create a reproducible toolchain setup and verify that the target phone's CPU supports every selected compiler flag.

### Stage C — Android native target

Script: `tools/android/build_game.sh`

It uses the NDK CMake toolchain, `arm64-v8a`, API 30, and the SDK installed in Stage B. The CMake project also invokes host-side code generation for cross builds, so a host `rexglue` executable must be built and discoverable.

**Exit condition:** SDK build passes, native configure passes, native build passes, and outputs are checked as ARM64 ELF shared libraries.

### Stage D — Shader preparation (Mali work required)

Script: `tools/android/make_spirv.sh`

The inspected script explicitly describes Adreno-specific shader compiler workarounds. It must not be treated as a Mali-G57 shader pipeline.

Before enabling this stage for Mali:
- inspect the primary renderer's Vulkan feature requirements;
- obtain Vulkan device properties/features from the target phone;
- compare requirements against the Mali reference's documented fallbacks;
- implement and test only the applicable shader/texture fallbacks;
- keep user-generated game shader caches local and out of GitHub.

### Stage E — APK packaging

Script: `tools/android/build_apk.sh`

The script uses Java 17, Android platform 36, build-tools 36.0.0, NDK-provided libc++, `aapt2`, `d8`, `zipalign`, and `apksigner`. Its toolchain assumptions need to be pinned explicitly; the native scripts separately target API 30 and the manifest has min SDK 30 / target SDK 34.

**Important:** the ordinary developer APK layout can contain compiled game code and must remain private. The candidate public shell path is `RELEASE=1` plus `tools/android/make_shell.sh`, which verifies the shell layout. Do not upload a developer APK or any game-derived library/shader as a workflow artifact.

### Stage F — Optional on-device compiler

Script: `tools/android/build_llvm.sh`

This builds LLVM 19.1.5 for Android and is optional/high-cost. The upstream script estimates about 1.5 GB RAM per build job and about 4 GB during linking. Do not enable this in CI until it is proven necessary and runner memory/time are budgeted.

## Vulkan diagnostic prepared

A separate diagnostic-only Android app now lives in `tools/vulkan-diagnostic/`. It queries device properties, selected Vulkan feature bits, texture-format sampling, and MSAA limits. It does not include game code or request access to game files. Its build workflow is `.github/workflows/mali-vulkan-diagnostic.yml`; it produces a short-lived GitHub Actions artifact for local device testing.

The diagnostic APK built successfully and was run on the target Moto G35 5G. The collected report is recorded in [MALI_G57_DEVICE_REPORT.md](MALI_G57_DEVICE_REPORT.md). It confirms Vulkan 1.3.278, buffer device address, descriptor indexing, and shaderInt64; BC compression and clipDistance are unavailable. A downstream patch is prepared to enable the upstream BC1-BC5 CPU decoder on Android; its applicability is checked by `.github/workflows/upstream-patch-check.yml`. This is a capability inventory and source-level adaptation, not a compatibility verdict.

## Next implementation sequence

1. [x] Build and run the standalone Vulkan diagnostic on the target phone.
2. [x] Record the device report and compare its initial results with the primary renderer source.
3. Audit clip-distance use and Vulkan feature requirements in the renderer and dependency layer.
4. Adapt and validate the existing BC1-BC5 CPU decode path for Android; do not assume ASTC is a direct BC replacement.
5. Finish dependency source/revision/license inventory for the external SDK/codegen pieces.
6. [x] Prepare a portable Android environment patch to remove the `~/android-tools/env.sh` dependency and expose NDK r29 through environment variables (patch check pending).
7. Execute the pinned source-preparation script and build the host-side codegen tool.
8. Validate Stage B independently before starting Stage C.
9. Design a Mali-specific shader path before Stage D.
10. Package only the clean public shell after verifying its contents.
7. Validate Stage B independently before starting Stage C.
8. Design a Mali-specific shader path before Stage D.
9. Package only the clean public shell after verifying its contents.

## Explicit non-goals

- No disc images, title updates, extracted assets, generated game code, game libraries, game shaders, save data, memory dumps, or shader caches in this repository.
- No public artifact containing game-derived output.
- No claim that Mali-G57 MC4 is supported until the app is tested on the actual device.
