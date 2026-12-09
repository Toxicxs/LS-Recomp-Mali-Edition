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

### Stage A — Source preparation (not started)

The primary repository's Android scripts expect a local `rexglue-sdk/` checkout and a host-side SDK/codegen tool. The root source tree reviewed here does not include a `.gitmodules` file or a checked-in `rexglue-sdk/` directory.

**Required before build:** document the exact SDK source URL/revision, fetch method, and patch set; record all dependency licenses; verify host codegen tools. Do not guess a moving dependency revision.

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

The app has not yet been built or tested on the target phone. Treat the native probe as an initial capability inventory, not a compatibility verdict.

## Next implementation sequence

1. Run the diagnostic workflow and install the APK on the target phone.
2. Collect the complete report and compare it with the primary renderer's actual Vulkan requirements.
3. Finish dependency source/revision/license inventory for the external SDK/codegen pieces.
4. Make toolchain setup reproducible and remove the `~/android-tools/env.sh` dependency from CI execution.
5. Validate Stage B independently before starting Stage C.
6. Design Mali shader handling before Stage D.
7. Package only the clean public shell after verifying its contents.

## Explicit non-goals

- No disc images, title updates, extracted assets, generated game code, game libraries, game shaders, save data, memory dumps, or shader caches in this repository.
- No public artifact containing game-derived output.
- No claim that Mali-G57 MC4 is supported until the app is tested on the actual device.
