# v0.5.0 on-device game build migration for Mali

Status date: 2026-12-15

## Objective

Replace the previous separate game-pack input with the official upstream v0.5.0-android flow:
the Android app installs the player's own GTA V data, generates the game's C++ sources,
compiles the private ARM64 game library on the phone, and translates shaders during play.

The target remains the Moto G35 (Unisoc T760, Mali-G57 MC4, Android 15, 4 GB RAM).

## Work branch

All migration work is isolated on:

`migration/v0.5.0-on-device-game-build`

The default `main` branch is not modified by this migration.

## Verified upstream implementation

The official upstream v0.5.0-android source includes:

- `tools/android/app/java/com/gtavrecomp/app/SetupActivity.java` with
  `nativeBuildGame(...)` and the three user-owned input selectors.
- `gtav/src/android_setup_jni.cpp` with JNI entry points for data installation and
  on-device game compilation.
- `loader/src/install.cpp` with `RunAndroidOnDevice`, the code-generation,
  compiler and linker pipeline.
- The APK packaging path for the on-device tools: ReXGlue codegen, Clang, LLD,
  XenosRecomp, DXC and the clean-room build kit.

The upstream v0.5.0 Android release reports a successful on-device build on a Galaxy S23 FE.
That result is not evidence that the Moto G35 will complete the same workload.

## Migration implementation sequence

1. Use the upstream complete Android source archive, verifying its published SHA-256.
2. Keep the exact dependency revisions bundled in that archive; do not mix them with the
   previous older dependency pins.
3. Apply the upstream ReXGlue, Plume and XenosRecomp patches from that archive.
4. Rebase the downstream BC1-BC5 Android fallback onto the v0.5.0-android texture loader.
5. Rebase the portable Android SDK/NDK environment patch onto all v0.5.0 Android build
   scripts needed to build the release APK.
6. Build and inspect the release-layout APK, without any game-derived inputs or outputs in CI.
7. Audit and adapt upstream's Adreno-specific shader transformations for Mali in the setup compiler, runtime shader compiler and generated build kit.
8. Investigate the renderer's hard requirement for
   `vertexPipelineStoresAndAtomics`, which the target Mali-G57 does not expose.
9. Only after those gates, test game-data installation, on-device code generation,
   Clang/LLD compilation, shader translation and game startup on the phone.

## Current confirmed Mali work to preserve

- Plume Vulkan instance/device initialization and COPY queue submission.
- Plume upload/readback tests including mip chains after the host cache-maintenance fix.
- BC1-BC5 CPU decoder vectors.
- BC1-BC5 CPU decode to RGBA8 and Plume upload/readback: 320 compared bytes, zero mismatches.
- BC4/R8 and BC5/R8G8 GPU sampling tests.

These are useful renderer/texture foundations. They do not demonstrate that the full game
renderer starts or that a game library can be generated on the Moto G35.

## Non-negotiable clean-room boundary

Never put the user's Disc 1 ISO, Disc 2 ISO, TU27, extracted game data, generated game C++,
`libgtav_game.so`, translated shaders, save files or a per-user game pack into this public
repository, GitHub Actions artifacts or public releases.

CI may build the clean public APK and its toolchain. Game-derived material must remain on the
user's phone and in app-private storage.

## Status at this revision

- v0.5.0-android source bundle/bootstrap: SHA-256 verification, extraction and upstream/downstream patch application pass in CI.
- Downstream BC fallback, portable environment and Mali shader compatibility patches: rebased
  for v0.5.0-android; CI application check still required.
- Full Android release APK: not yet built from this migrated tree.
- Mali shader compatibility: open.
- Missing Vulkan feature fallback: open.
- On-device game build on Moto G35: not yet tested.
- Game launch on Moto G35: not yet proven.
