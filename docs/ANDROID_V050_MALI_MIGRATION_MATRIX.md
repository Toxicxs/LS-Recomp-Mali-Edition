# Android v0.5.0 migration: integration matrix

Date: 2026-12-15

Target upstream source: `andrewnakas/gtav-recomp@51d0fea` (the source revision named by the Android v0.5.0 release notes).
Downstream target: this repository's `migration/upstream-v0.5.0-android-build` branch.
Device: Moto G35 5G, Unisoc T760, Mali-G57 MC4, 4 GB RAM, Android 15.

This document is a source-level integration plan. It does not claim that an Android APK, the game library, or the complete renderer has been built.

## Verified device facts

| Vulkan capability | Moto G35 report v2 |
|---|---|
| bufferDeviceAddress | YES |
| descriptorIndexing | YES |
| shaderInt64 | YES |
| vertexPipelineStoresAndAtomics | NO |
| clipDistance | NO |
| BC compression / BC1, BC3, BC7 sampling | NO |
| R8, R8G8, RGBA8 sampled + linear + transfer destination | YES |
| R16G16_UNORM and RGBA16_UNORM linear filtering | NO |
| Vulkan API | 1.3.278 |

The full report is recorded in `docs/MALI_G57_DEVICE_REPORT.md`.

## Critical upstream version finding: Mali feature-gate fix is newer than Android v0.5.0 pin

Upstream commit `c95edec87680ba1062ff796c27bc27eed57ff0cf` (Dec 5, 2026), titled “Android: Mali GPUs without vertexPipelineStoresAndAtomics start (#59)”, contains a compatibility fix for Mali devices without `vertexPipelineStoresAndAtomics`.

A GitHub compare of `c95edec` against the Android v0.5.0 source pin `51d0fea` reports that `51d0fea` is the merge base and is 61 commits behind `c95edec`. Therefore **the Android v0.5.0 source pin does not contain this Mali fix**.

The upstream change:
- makes `vulkan_require_vertex_pipeline_stores_and_atomics` default off on Android;
- lets REX Vulkan device creation continue when the feature is absent, if the requirement is disabled;
- lets the command processor continue instead of rejecting the device;
- explicitly warns that vertex-shader memory exports are not emulated and affected emulated-GPU draws fail.

The upstream commit states that GTA V's native renderer does not use this feature; the emulated GPU needs it only for vertex-shader memory exports. This is a plausible way for the native renderer to initialize on the Moto G35, but it is not a guarantee of full gameplay. Backport the narrowly scoped SDK changes and diagnostics to the pinned release dependency. Do not wholesale advance all dependencies by 61 commits.

## clipDistance audit

The device reports `clipDistance=NO`. This report alone does not show whether the pinned native renderer or its SPIR-V uses clip distances. Audit the native renderer's pipeline state and generated shaders before changing feature requirements. If use is found, isolate affected pipelines and implement/test a fallback rather than globally assuming the feature is optional.

## Existing migration gates

| Gate | Evidence | Result |
|---|---|---|
| Existing Mali BC1-BC5 CPU decode patch applies to upstream Android release source | GitHub Actions run 49645041692 | PASS |
| Existing portable Android build environment patch applies to upstream Android release source | GitHub Actions run 49645041692 | PASS |
| Android on-device build implementation exists upstream | Installer::RunAndroidOnDevice, Codegen, CheckGenerated, Compile, LinkAndroid at 51d0fea | Source verified |
| On-device build keeps its output under app-private storage | SetupActivity.buildGame() and RunAndroidOnDevice() | Source verified |
| Moto G35 completes full codegen, Clang compile and LLD link | No device run | NOT TESTED |
| Full GTA V renderer starts on Mali-G57 | No renderer run | NOT TESTED |

## Downstream application inventory

The current repository tree contains the Vulkan diagnostic app and compiler self-test app, but no GTA V launcher application, `SetupActivity.java`, `BuildService.java`, or `tools/android/` packaging scripts. Those files must be introduced from the pinned upstream Android implementation and integrated with this fork's native libraries; they are not an existing downstream setup flow that can simply be patched.

## Components to port

| Upstream component | Purpose | Mali migration rule |
|---|---|---|
| `loader/src/install.cpp` | Stages XEX files, runs codegen, checks generated hashes, compiles and links game library | Port build pipeline; preserve app-private paths |
| `loader/src/install.h` | Exposes installer entry points | Add on-device build entry point without removing existing install path until tested |
| `gtav/src/android_setup_jni.cpp` | JNI bridge to on-device builder | Port with explicit error propagation and private paths |
| Android `SetupActivity.java` | Runs install/adopt, then buildGame | Keep game data local |
| Android `BuildService.java` | Foreground service + wake lock | Validate Android 15 foreground-service behavior |
| `tools/android/build_llvm.sh` | Builds ARM64 Clang and LLD for execution by app | Measure executable mapping and linker peak RAM on device |
| `tools/android/make_kit.sh` | Packages clean-room manifests, hashes, headers and interface names | Do not copy Adreno shader rewrites unchanged |
| `tools/android/build_apk.sh` | Packages public shell and build tools | Keep generated game library out of public APK/artifacts |

## Mali shader kit and texture policy

At upstream 51d0fea, `tools/android/make_kit.sh` applies Adreno-specific shader edits. Initially preserve the original XenosRecomp shader header for Mali; add only targeted changes after a reproducible compiler failure.

BC1/BC2/BC3 should decode to RGBA8; BC4 to R8_UNORM; BC5 to R8G8_UNORM. The phone's report confirms these host formats support sampling, linear filtering and transfer destination. Do not substitute ASTC for BC bitstreams.

## 4 GB memory policy

Upstream uses `MemAvailable` and estimates 384 MB per concurrent Clang job after reserving 1536 MB on Android. For this 4 GB phone, hard-cap Android Clang parallelism at one job, check available memory before compile/link, keep generated files in app-private storage, and avoid concurrent codegen and shader compilation. Do not lower the reserve without measurements. A single translation unit or LLD may still exceed available memory.

## Next implementation order

1. Introduce the upstream Android launcher/setup app and port the installer build pipeline/JNI.
2. Port foreground build service and app-private build directory.
3. Package public Clang/LLD/codegen tools and clean-room kit.
4. Backport and validate the Mali `vertexPipelineStoresAndAtomics` compatibility change in the pinned REX SDK.
5. Audit `clipDistance` use in native pipelines and shaders.
6. Keep the Mali shader kit free of unproven Adreno-only rewrites.
7. Build the public Android shell APK; verify `libgtav_game.so` and game-derived data are absent.
8. Run codegen/compile/link locally on Moto G35 with the user's local game files. Capture stage logs and memory measurements.
9. Test Vulkan renderer initialization and shader compilation separately from Plume COPY/texture tests.

## Safety and release boundary

The public APK may contain generic compiler tools, code generators, clean-room manifests, reference hashes and interface names. It must not contain game data, generated GTA V C++ sources, compiled game library or game shaders. Do not upload these outputs as public Actions artifacts.

## Current status

- Patch compatibility: PASS.
- Android v0.5.0 source-level build pipeline: verified.
- Moto G35 Vulkan capability report v2: received.
- Mali feature-gate backport: identified, NOT IMPLEMENTED.
- clipDistance audit: NOT STARTED.
- Downstream GTA V launcher / SetupActivity / BuildService: absent; upstream Android app must be introduced.
- Installer/JNI/Java integration: NOT STARTED.
- Mali-safe shader kit: NOT IMPLEMENTED.
- Full native Android build: NOT RUN.
- Moto G35 game code generation and link: NOT RUN.
- GTA V renderer/gameplay: NOT TESTED.


## Updated phone test results — 2026-12-15

The user's latest combined report supersedes earlier “not run yet” placeholders where a later result is explicitly present:

| Test | Latest result |
|---|---|
| BC1–BC5 decoder vectors | PASS (8/8) |
| BC1–BC5 CPU decode to Vulkan GPU sampling | PASS (320 channel comparisons, 0 mismatches) |
| BC4/R8 and BC5/RG8 native-format GPU sampling | PASS (64 comparisons, 0 mismatches) |
| Vulkan RGBA8 footprint upload/readback, mip/layer/offset/padded-row case | PASS (64 bytes, 0 mismatches) |
| Vulkan compute shader texture sampling | PASS (256 channel comparisons, 0 mismatches) |
| Plume instance/device/COPY queue | PASS |
| Plume 1x1 texture round trip | PASS (4 bytes, 0 mismatches) |
| Plume 7x5 odd-size texture round trip | FAIL (139 mismatches, first offset 0) |
| Plume 13x9 and 16x8 mip chain | NOT REACHED in the failing run |

The latest report includes older duplicated placeholder text, so only explicit PASS/FAIL result blocks above are treated as executed tests.

## Plume odd-width transfer failure

The probe stops immediately after the 7x5 failure, so larger odd extents and mip-chain behavior remain unknown. The pinned Plume Vulkan backend translates placed-footprint `rowWidth` into Vulkan `bufferRowLength`; the current probe passes a tight 7-texel row width for RGBA8 (28 bytes). The observed mismatch does not yet identify whether the issue is footprint pitch/alignment, mapped staging-buffer cache handling, or the driver.

Next action: expand the isolated probe to compare tight versus padded row pitches, non-zero aligned offsets, and per-row guard patterns; log actual/expected values and continue all cases. Do not apply a guessed production fix based on the single failure.

## Current test status update

- BC1–BC5 CPU decoder vectors: PASS on device.
- BC1–BC5 decode + GPU sample path: PASS on device.
- BC4/R8 and BC5/RG8 host-format sample path: PASS on device.
- Vulkan RGBA8 footprint transfer and compute sampling: PASS on device.
- Plume COPY queue and 1x1 texture transfer: PASS on device.
- Plume odd 7x5 texture transfer/readback: FAIL; diagnosis in progress.
- Plume larger odd extent and mip-chain cases: NOT TESTED because the probe exits on the first failure.
- Mali `vertexPipelineStoresAndAtomics` feature-gate backport: NOT IMPLEMENTED.
- `clipDistance` audit: NOT STARTED.
- Android launcher/JNI/installer integration: NOT STARTED.
- Full on-device codegen, Clang compile, LLD link and GTA V renderer/gameplay: NOT RUN / NOT TESTED.
