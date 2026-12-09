# Upstream audit — initial findings

Audit date: 2026-12-09

## Scope

This is a documentation-only review of the public upstream repositories. No upstream source code has been copied into this repository, and no Android build has been started.

## Primary recompilation base

Repository: https://github.com/andrewnakas/gtav-recomp

- The upstream project documents an Android ARM64 path and provides separate scripts for SDK, game, SPIR-V, and APK stages.
- Its documented Android toolchain uses Android NDK r29, API 30, arm64-v8a, and ARMv8.2-A/LSE-oriented compiler flags.
- Its Android status notes describe an existing Android runtime and native renderer, but also describe unfinished/experimental work and device testing centered on Snapdragon/Adreno hardware.
- The upstream README identifies the project license as GNU GPL version 3 or later. Bundled third-party dependencies retain their own licenses.
- The upstream project explicitly prohibits publishing generated game code, game libraries, translated game shaders, disc images, title updates, or packages containing these materials.

## Android/Mali reference

Repository: https://github.com/prollynotzjay/ZMOD-Liberty

- This is a separate game's Android port and must be treated as a technical reference, not as a replacement renderer or drop-in source tree.
- Its current README describes Mali-specific investigation areas including shaderInt64 fallback, BC/DXT texture decoding, clip-distance workarounds, MSAA selection, and Android C++ library gaps.
- It documents Vulkan buffer-device-address support as a requirement and describes Mali support as experimental.
- Its documented test device is a Dimensity 8400 with Mali-G720. That does not establish compatibility with Mali-G57 MC4.
- The repository identifies GPL-3.0 licensing; confirm exact notices and dependency licenses before adapting any code.

## Android interface reference

Repository: https://github.com/XHYN-PH/XHYN-IV-recomp

- Useful areas to study include Android launcher flow, touch controls, controller handling, settings, diagnostics, and packaging.
- It is also a different game's port. UI or Android platform code must be evaluated for technical fit and license compatibility before reuse.
- No files have been copied from this repository.

## Target-device implications

The initial target remains the Unisoc T760 / Mali-G57 MC4 phone.

Before claiming support, collect the device's actual Vulkan properties and feature bits. At minimum, investigate Vulkan API level, bufferDeviceAddress (core or extension), descriptor indexing, shaderInt64, BC texture support, clip-distance support, and usable MSAA modes. GPU model names alone are not sufficient to determine compatibility.

The Mali reference's recent shaderInt64 fallback is a promising research lead, but it is not proof that the primary renderer can use the same implementation unchanged.

## Build strategy

Do not begin a full build yet. The next engineering task is a source-tree and license map for the exact upstream revision intended for integration. Then establish a staged, reproducible Android baseline:

1. Host tools and dependency/toolchain setup.
2. ReXGlue SDK Android cross-build.
3. Game/runtime Android cross-build and code generation.
4. SPIR-V/shader preparation, with explicit Mali capability checks.
5. APK shell/package build and artifact validation.

Keep these stages independent so failures can be isolated and expensive jobs are not repeated unnecessarily.

## Clean-room and repository rules

- Never commit disc images, title updates, extracted game assets, generated game code, game libraries, translated game shaders, save data, or shader caches.
- Never place credentials or tokens in source files or workflow logs.
- Keep any generated game-specific output local to the user's own machine/device.
- Preserve upstream copyright and license notices for any code that is eventually adapted.
- Do not publish an APK or artifact containing game-derived material.

## Current audit outcome

The primary project has an Android build path worth evaluating, but its Mali-G57 compatibility is unproven. The next step is exact-revision source mapping and dependency/license verification, not a full compile.
