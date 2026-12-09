# Upstream audit — initial findings

Audit date: 2026-12-09

## Scope and reviewed revisions

This is a documentation-only review of public upstream repositories. No upstream source code has been copied into this repository, and no Android build has been started.

| Role | Repository | Reviewed commit | License metadata |
|---|---|---|---|
| Primary recompilation base | https://github.com/andrewnakas/gtav-recomp | `2a76184f563e4b604a88bea8eeed1334e77f3220` | GPL-3.0 |
| Android/Mali reference | https://github.com/prollynotzjay/ZMOD-Liberty | `8c60674735e483740986374e07ff3542ba7d41be` (`mali-dimensity-8400`) | GPL-3.0 |
| Android UI/input reference | https://github.com/XHYN-PH/XHYN-IV-recomp | `025986db1a24aec73ebccc60aac4c235fd820da4` | GPL-3.0 |

These are review pins, not copied source trees. The primary project alone is the planned foundation for game-specific runtime and renderer code. The other projects are references for Android platform, UI, input, and Mali compatibility research; their engines/renderers are for a different game and are not drop-in replacements.

## Primary recompilation base

Repository: https://github.com/andrewnakas/gtav-recomp

- The upstream project documents an Android ARM64 path and provides separate scripts for SDK, native target, SPIR-V, APK, and clean shell packaging.
- Its Android scripts use NDK CMake, ABI `arm64-v8a`, Android API 30, C++23, and ARMv8.2-A/LSE-oriented compiler flags.
- The Android package script additionally expects Android platform 36 and build-tools 36.0.0; these toolchain assumptions must be pinned consistently before CI.
- Its Android status notes describe device testing centered on Snapdragon/Adreno hardware. This does not establish Mali-G57 compatibility.
- Repository license metadata identifies GNU GPL version 3. Bundled third-party dependencies retain their own licenses.
- The upstream project explicitly prohibits publishing generated game code, game libraries, translated game shaders, disc images, title updates, extracted assets, or packages containing these materials.
- The inspected `make_spirv.sh` contains Adreno-specific shader workarounds. It must not be used unchanged as the Mali shader pipeline.
- The Android scripts expect a local `rexglue-sdk/` checkout and host-side codegen tools; this dependency setup must be pinned and made reproducible before CI.

## Android/Mali reference

Repository: https://github.com/prollynotzjay/ZMOD-Liberty

- This is a separate game's Android port and must be treated as a technical reference, not as a replacement renderer or drop-in source tree.
- Its current README describes Mali-specific investigation areas including shaderInt64 fallback, BC/DXT texture decoding, clip-distance workarounds, MSAA selection, and Android C++ library gaps.
- It documents Vulkan buffer-device-address support as a requirement and describes Mali support as experimental.
- Its documented test device is a Dimensity 8400 with Mali-G720. That does not establish compatibility with Mali-G57 MC4.
- Repository license metadata identifies GPL-3.0. Check all dependency licenses separately before adapting code.

## Android interface reference

Repository: https://github.com/XHYN-PH/XHYN-IV-recomp

- Useful areas to study include Android launcher flow, touch controls, controller handling, settings, diagnostics, and packaging.
- It is also a different game's port. UI or Android platform code must be evaluated for technical fit and license compatibility before reuse.
- Repository license metadata identifies GPL-3.0. Check all dependency licenses separately.
- No files have been copied from this repository.

## Target-device implications

The initial target remains the Unisoc T760 / Mali-G57 MC4 phone.

Before claiming support, collect the device's actual Vulkan properties and feature bits. At minimum, investigate Vulkan API level, bufferDeviceAddress (core or extension), descriptor indexing, shaderInt64, BC texture support, clip-distance support, and usable MSAA modes. GPU model names alone are not sufficient to determine compatibility.

The Mali reference's shaderInt64 fallback is a research lead, not proof that the primary renderer can use the same implementation unchanged. The target phone's diagnostic reports Vulkan 1.3.278, bufferDeviceAddress, descriptorIndexing, and shaderInt64 as available; BC texture compression and clipDistance are unavailable. See [MALI_G57_DEVICE_REPORT.md](MALI_G57_DEVICE_REPORT.md) for the full matrix and implications.

## Build strategy

The exact source map, script roles, toolchain mismatches, and build blockers are documented in [ANDROID_BUILD_STAGE_MAP.md](ANDROID_BUILD_STAGE_MAP.md). Do not start a full build until the SDK dependency and host codegen setup are pinned and reproducible.

## Clean-room and repository rules

- Never commit disc images, title updates, extracted game assets, generated game code, game libraries, translated game shaders, save data, or shader caches.
- Never place credentials or tokens in source files or workflow logs.
- Keep any generated game-specific output local to the user's own machine/device.
- Preserve upstream copyright notices and license terms for any code that is eventually adapted.
- Do not publish an APK or artifact containing game-derived material. Use only the verified clean shell packaging path for any public artifact.

## Current audit outcome

The primary project has an Android build path worth evaluating, but its Mali-G57 compatibility is unproven. The standalone diagnostic has now been built and tested on the target phone. Source review found an existing BC1-BC5 CPU decoder that is enabled only for iOS; a downstream patch now enables the same decoder on Android, pending patch-CI verification, native compilation, and device texture testing. A text search found no explicit clipDistance/shaderClipDistance use in the pinned primary renderer sources or the inspected Plume/ReXGlue downstream patches, but Vulkan backend feature negotiation still requires review. Direct dependency revisions and observed licenses are recorded in [ANDROID_DEPENDENCY_PINS.md](ANDROID_DEPENDENCY_PINS.md). A full game build is not yet justified.
