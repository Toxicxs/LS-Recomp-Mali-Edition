# LS-Recomp-Mali-Edition

**Native Five Mali Edition** is an independent Android ARM64 software adaptation and integration project focused on investigating compatibility with ARM Mali GPUs.

The initial device target is a phone using a Unisoc T760 platform and Mali-G57 MC4 GPU. Device compatibility is experimental and will not be claimed until builds and repeatable on-device tests confirm it.

## Development approach

- Use the selected upstream recompilation project as the primary game and renderer foundation.
- Study established Android/Mali ports for platform, Vulkan, shader, texture, input, and diagnostics techniques.
- Adapt only components that are technically compatible and properly licensed.
- Keep Android build stages separate and verify each stage before running expensive compilation jobs.

See the [Android ARM64 / Mali port plan](docs/ANDROID_MALI_PORT_PLAN.md), [upstream audit](docs/UPSTREAM_AUDIT.md), [Android build-stage map](docs/ANDROID_BUILD_STAGE_MAP.md), and [three-file launcher integration findings](docs/ANDROID_THREE_FILE_FLOW_BLOCKERS.md) for the roadmap, reviewed upstream revisions, and current technical blockers. A standalone [Mali Vulkan and BC Decoder Diagnostic](tools/vulkan-diagnostic/README.md) collects device capabilities and runs native ARM64 BC1-BC5 decoder vectors.

## Upstream projects and acknowledgements

This project studies and may adapt compatible work from:

- [gtav-recomp](https://github.com/andrewnakas/gtav-recomp) — andrewnakas.
- [ZMOD-Liberty](https://github.com/prollynotzjay/ZMOD-Liberty) — prollynotzjay.
- [XHYN-IV-recomp](https://github.com/XHYN-PH/XHYN-IV-recomp) — XHYN-PH.
- [LibertyRecompAndroid](https://github.com/vaduur/LibertyRecompAndroid) — vaduur.
- ReXGlue SDK and their respective upstream contributors.

All upstream authors retain credit for their original work. Any incorporated code must retain its applicable copyright notices and license terms.

## Important notices

- This repository does not include game images, title updates, proprietary assets, generated game code, shader caches, or user save data.
- Users must supply files they are legally entitled to use. Do not upload or distribute copyrighted game data or generated files derived from it.
- This is an independent, unofficial project. It is not affiliated with or endorsed by Rockstar Games or Take-Two Interactive.
- All third-party components remain subject to their own licenses and notices.

## Current status

The Android ARM64 public shell and its native libraries compile successfully in GitHub Actions. Eight host-side BC1-BC5 output vectors against the exact pinned-upstream decoder pass. A diagnostic-only Android ARM64 APK containing those decoder functions has also built and passed APK ABI/package verification. Running the native tests on the Moto G35 and validating Vulkan texture upload, rendering, visual quality, and performance remain outstanding.

## Android build and diagnostics

- The Mali Edition Android setup and support hub are localized for Brazilian Portuguese (pt-BR).
- The in-app support hub lets users prepare bug reports, suggestions, and optional diagnostic-log shares. Sharing is user-initiated; the app does not automatically upload logs or device data.
- APK packaging preserves the complete build output in `build-apk.log` and uploads that log even when packaging fails, making the failing compiler or packaging step diagnosable.
- The on-device C++ build screen reports completed/total source files, a real file-based percentage, the active source, elapsed time, an average-based ETA, a qualified long-file warning, and a toggleable technical log. See [compiler progress and diagnostics](docs/ANDROID_ON_DEVICE_COMPILER_PROGRESS.md).
- The clean-room APK packages the Android setup and on-device compiler toolchain. It does not contain a prebuilt GTA V player library or game pack; those are separate, user-supplied/on-device steps.
- The Mali-G57 compatibility fallback is validated separately. The unsupported Vulkan memexport path remains guarded and must not be treated as implemented until a real dispatch path and device validation exist.

Build validation is staged: source preparation and static checks, native/toolchain compilation, APK packaging and signature/ABI verification, device installation/startup, on-device Game Pack generation, and finally game rendering/performance. Passing an earlier stage does not imply that later stages have passed.
