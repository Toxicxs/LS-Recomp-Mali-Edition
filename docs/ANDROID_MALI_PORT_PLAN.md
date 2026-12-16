# Android ARM64 / Mali Port Plan

## Project goal

Prepare an Android ARM64 adaptation of the upstream recompilation project, with a compatibility investigation for Mali GPUs. The initial device target is a phone using a Unisoc T760 and Mali-G57 MC4.

Mali-G57 compatibility is a development target, not a confirmed result. Do not advertise the target device as supported until builds and repeatable on-device tests confirm it.

## Upstream roles

- **Primary game/recompilation base:** https://github.com/andrewnakas/gtav-recomp
  - Keep its game-specific recompilation, generated interfaces, hooks, and renderer as the primary foundation.
  - Review its Android status and build documentation before changing build steps.
- **Android/Mali reference:** https://github.com/prollynotzjay/ZMOD-Liberty
  - Study Android NDK compatibility work, Vulkan capability handling, texture-format fallbacks, shader workarounds, and Mali testing notes.
  - This is a different game's renderer and runtime. Treat its fixes as investigation leads, not drop-in code.
- **Android interface/reference:** https://github.com/XHYN-PH/XHYN-IV-recomp
  - Study launcher flow, touch controls, controller handling, settings, diagnostics, and Android packaging.
  - Reuse or adapt code only after checking its license and dependency compatibility.

## Engineering rules

1. Preserve the primary project's own renderer and game-specific code unless a change is demonstrated to be necessary.
2. Do not copy an entire renderer or game engine from the Android/Mali reference project.
3. Check Vulkan device features and extensions at runtime. Do not assume all Mali GPUs expose the same capabilities.
4. Prefer capability-based fallbacks over GPU-name checks where practical.
5. Keep Android packaging, native libraries, and game-generated outputs clearly separated.
6. Never commit game ISOs, title updates, proprietary game assets, generated game code, shader caches, or user save data.
7. Preserve upstream copyright notices, licenses, and attribution. Verify the exact license of every source tree and dependency before incorporating code.
8. Do not publish APKs or packs containing copyrighted game material. Distribute only project code and permitted build outputs.

## Staged implementation

### Stage 1 — Source and license audit
- Pin the exact upstream commits to be evaluated.
- Map the Android build scripts, NDK/SDK requirements, CMake targets, native libraries, and packaging flow.
- Record the license of each upstream project and dependency.
- Identify which Android components are reusable without importing the other game's engine or renderer.

**Exit condition:** a reproducible source map and a license/attribution checklist.

### Stage 2 — Android build baseline
- Establish the upstream Android build on a supported Linux build environment.
- Keep build steps separate: toolchain/dependencies, host-side code generation, Android native targets, shaders, and APK packaging.
- Add artifact checks after each stage so failures are localized.
- Do not run a long full build until the required source trees and scripts are present.

**Exit condition:** a successful baseline build for the upstream-supported Android target, with logs and artifact verification.

### Stage 3 — Mali capability investigation
- Collect Vulkan device features and extensions from the target phone.
- Specifically check buffer device address, descriptor indexing, shader integer support, texture compression support, and other features required by the primary renderer.
- Compare requirements with the Mali reference project's documented fallbacks.
- Implement only the fallbacks that apply to the primary renderer and validate each change independently.

**Exit condition:** a documented feature matrix and a minimal, reviewable set of Mali-specific changes.

### Stage 4 — Device validation
- Install a debug build on the target device.
- Test startup, rendering, input, audio, memory use, thermal behavior, and repeated launches.
- Capture Vulkan diagnostics and crash logs for every failure.
- Do not claim support based only on a successful compile or APK installation.

**Exit condition:** repeatable on-device test results with known limitations documented.

### Stage 5 — Release preparation
- Recheck licenses, notices, and clean-room requirements.
- Confirm that no game-derived files or private credentials are included.
- Verify APK contents and signing configuration.
- Publish only permitted artifacts, with an accurate compatibility statement.

## Build workflow policy

The repository has a lightweight structure check and a separate diagnostic-only Android APK workflow. The diagnostic APK includes the pinned upstream BC1-BC5 decoder vectors and is built for Android ARM64 only. It does not build or package game-specific code. Keep expensive full-game compilation disabled until dependency and renderer compatibility audits are complete.

Future workflows should use independent jobs or scripts for dependency setup, host tools, Android native compilation, shader processing, packaging, and artifact verification. Cache only reproducible toolchain/dependency data; never cache or upload proprietary game data.

## Current status

- [x] Repository skeleton and ignore rules created.
- [x] Lightweight repository validation workflow created.
- [x] Android/Mali investigation plan documented.
- [x] Audit and pin upstream source revisions.
- [x] Record direct dependency revisions and observed licenses in [ANDROID_DEPENDENCY_PINS.md](ANDROID_DEPENDENCY_PINS.md).
- [x] Verify the Android BC fallback patch against the pinned upstream source.
- [x] Review Plume Vulkan feature negotiation: no explicit clipDistance dependency found; descriptor indexing and buffer device address are optional and present on the target.
- [x] Compile the Android ARM64 shell libraries with the BC fallback patch enabled (workflow run `48344240931`).
- [x] Add host-side correctness vectors for the exact pinned-upstream BC1-BC5 decoder functions (workflow run `48364942516`).
- [x] Build an ARM64 diagnostic APK that embeds the exact upstream decoder functions and exposes an on-device vector-test button (workflow run `48365615597`).
- [ ] Install the diagnostic APK on the Moto G35 and run all eight vectors on-device.
- [ ] Validate the decoder through the Android texture upload/render path and inspect output on the Mali-G57.
- [x] Establish a clean Android ARM64 public-shell build baseline (not a full game build).
- [x] Inspect target-device Vulkan capabilities (see [MALI_G57_DEVICE_REPORT.md](MALI_G57_DEVICE_REPORT.md)).
- [x] Add a narrow ReXGlue v0.10.0 Android startup fallback for missing `vertexPipelineStoresAndAtomics`; it preserves the actual unsupported feature bit.
- [x] Audit the vertex memory-export limitation: compute-shader translation scaffolding exists, but the pinned primitive scheduler does not select it and the Vulkan command processor does not dispatch it. Keep the per-draw failure guard until a complete compute/raster fallback is implemented and tested.
- [x] Verify the existing `shaderClipDistance` / `shaderCullDistance` fallback and add regression guards; the phone's `shaderCullDistance` value is still unknown.
- [x] Reconcile Stage 17/18 Plume transfer failures with the later Stage 22 report: the tested pitch/offset/mip-chain and decoded-BC paths pass with 0 mismatches.
- [ ] Validate native compressed BC Plume formats, GTA V texture-cache integration, and actual game rendering on the Mali-G57.
- [ ] Produce and validate a permitted APK artifact.

The ARM64 diagnostic APK build proves compilation and packaging only. The host-side vector test passed; the native ARM64 test still needs to be run on the phone. Neither result proves end-to-end texture upload, shader behavior, or GPU performance.
