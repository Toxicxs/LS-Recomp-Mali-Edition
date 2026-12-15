# Android v0.5.0 migration: integration matrix

Date: 2026-12-15

Target upstream source: `andrewnakas/gtav-recomp@51d0fea` (the source revision named by the Android v0.5.0 release notes).
Downstream target: this repository's `migration/upstream-v0.5.0-android-build` branch.
Device: Moto G35 5G, Unisoc T760, Mali-G57 MC4, 4 GB RAM, Android 15.

This document is a source-level integration plan. It does not claim that an Android APK, the game library, or the complete renderer has been built.

## Verified gates

| Gate | Evidence | Result |
|---|---|---|
| Existing Mali BC1-BC5 CPU decode patch applies to upstream Android release source | GitHub Actions run 49645041692 | PASS |
| Existing portable Android build environment patch applies to upstream Android release source | GitHub Actions run 49645041692 | PASS |
| Android on-device build implementation exists upstream | `Installer::RunAndroidOnDevice`, `Codegen`, `CheckGenerated`, `Compile`, `LinkAndroid` at 51d0fea | Source verified |
| On-device build keeps its output under app-private storage | `SetupActivity.buildGame()` and `RunAndroidOnDevice()` | Source verified |
| Target device completes full codegen, Clang compile and LLD link | No device run | NOT TESTED |
| Full GTA V renderer starts on Mali-G57 | No renderer run | NOT TESTED |

## Downstream application inventory

The current repository tree contains the Vulkan diagnostic app and compiler self-test app, but no GTA V launcher application, `SetupActivity.java`, `BuildService.java`, or `tools/android/` packaging scripts. Those files must be introduced from the pinned upstream Android implementation and integrated with this fork's native libraries; they are not an existing downstream setup flow that can simply be patched. This was checked against the complete Git tree for both `main` and this migration branch.

## Components to port

| Upstream component | Purpose | Mali migration rule |
|---|---|---|
| `loader/src/install.cpp` | Stages XEX files, runs codegen, checks generated hashes, compiles and links game library | Port build pipeline; retain downstream data-install and path conventions only after comparing APIs |
| `loader/src/install.h` | Exposes installer entry points | Add on-device build entry point without removing existing install path until end-to-end tested |
| `gtav/src/android_setup_jni.cpp` | JNI bridge to on-device builder | Port with explicit error propagation and app-private paths |
| Android `SetupActivity.java` | Runs install/adopt, then buildGame | Keep game data local; do not add a game-pack upload path |
| Android `BuildService.java` | Foreground service + wake lock during long build | Port service and validate Android 15 foreground-service behavior |
| `tools/android/build_llvm.sh` | Builds ARM64 Clang and LLD for execution by the app | CI may build public tools; device must still be tested for executable mapping and linker peak RAM |
| `tools/android/make_kit.sh` | Packages clean-room manifests, hashes, freestanding headers and interface names | **Do not copy shader rewrite unchanged**; it is explicitly documented as an Adreno workaround |
| `tools/android/build_apk.sh` | Packages public shell and build tools | Preserve clean-room boundary: no generated game library or game data in APK/artifacts |

## Mali-specific shader kit decision

At upstream 51d0fea, `tools/android/make_kit.sh` rewrites XenosRecomp's `shader_common.h` in two ways and comments that these are phone edits for Adreno:
1. Splits `vk::RawBufferLoad<float2>` into scalar float loads.
2. Replaces a 64-bit shift expression with a 32-bit shift to avoid an Adreno compiler assertion.

These substitutions are not proven necessary or correct for Mali. The kit generator for this fork must initially preserve the unmodified XenosRecomp shader header, then run a shader-translation/compilation test on the Mali device. Only add a targeted workaround if a reproducible Mali compiler failure demonstrates the need. Do not infer that the phone's `shaderInt64` Vulkan feature automatically guarantees DXC support for every shader expression.

The existing BC fallback remains enabled for Android: BC1/BC2/BC3 decode to RGBA8; BC4 to R8_UNORM; BC5 to R8G8_UNORM. BC1 remains RGBA8 on Android because B5G6R5 sampling was not validated on this Mali device.

## 4 GB memory policy

Upstream uses `MemAvailable` and estimates 384 MB per concurrent Clang job after reserving 1536 MB on Android. For a 4 GB phone, this normally selects one job, but that heuristic does not cap the largest translation unit, codegen, or LLD peak memory. The migration must:
- hard-cap Android Clang parallelism at one job for this device profile;
- check available memory before each compile/link phase and show a clear low-memory error;
- keep generated source and object files in app-private internal storage;
- avoid simultaneous codegen and shader compilation;
- retain the foreground service/wake lock and report progress;
- measure peak memory and build duration on the actual Moto G35 before claiming support.

Do not lower the upstream 1536 MB reserve without device evidence. If a single translation unit or LLD exceeds memory, stop safely and preserve the original game data rather than repeatedly retrying.

## Next implementation order

1. Introduce the upstream Android launcher/setup application and its four-input data-install UI, then port the installer build pipeline and JNI entry point as a separate, opt-in build action.
2. Port foreground build service and app-private build directory handling.
3. Package public Clang/LLD/codegen tools and clean-room kit; keep all user game inputs and generated game-specific outputs on-device.
4. Add a Mali shader-kit path that does not apply Adreno-only rewrites.
5. Build the public Android shell APK in CI, inspect ABI/library contents, and verify that `libgtav_game.so` is absent from the public artifact.
6. Run the build on the Moto G35 with the user's locally held game files. Capture per-stage logs and memory measurements; do not upload game-derived files or logs that contain proprietary content.
7. After a successful private game-library link, test Vulkan renderer initialization and shader compilation separately. The existing Plume COPY/texture tests are not proof of full game rendering.

## Safety and release boundary

The public APK may contain generic compiler tools, code generators, clean-room manifests, reference hashes, and interface names. It must not contain the user's game data, generated GTA V C++ sources, compiled game library, or game shaders. Do not upload those outputs as public Actions artifacts. The local game library is only considered generated after the device reports a successful LLD link and verifies the expected output file.

## Current status

- Patch compatibility: PASS.
- Source migration design: documented.
- Downstream GTA V launcher / SetupActivity / BuildService inventory: absent; upstream Android app must be introduced.
- Installer/JNI/Java integration: NOT STARTED.
- Mali-safe shader kit: NOT IMPLEMENTED.
- Full native Android build: NOT RUN.
- Moto G35 game code generation and link: NOT RUN.
- GTA V renderer/gameplay: NOT TESTED.
