# LS-Recomp-Mali-Edition

**Native Five Mali Edition** is an independent Android ARM64 software adaptation and integration project focused on investigating compatibility with ARM Mali GPUs.

The initial device target is a phone using a Unisoc T760 platform and Mali-G57 MC4 GPU. Device compatibility is experimental and will not be claimed until builds and repeatable on-device tests confirm it.

## Development approach

- Use the selected upstream recompilation project as the primary game and renderer foundation.
- Study established Android/Mali ports for platform, Vulkan, shader, texture, input, and diagnostics techniques.
- Adapt only components that are technically compatible and properly licensed.
- Keep Android build stages separate and verify each stage before running expensive compilation jobs.

See the [Android ARM64 / Mali port plan](docs/ANDROID_MALI_PORT_PLAN.md), [upstream audit](docs/UPSTREAM_AUDIT.md), and [Android build-stage map](docs/ANDROID_BUILD_STAGE_MAP.md) for the roadmap, reviewed upstream revisions, and current technical blockers. A standalone [Mali Vulkan Diagnostic](tools/vulkan-diagnostic/README.md) collects capability information from the target phone before any game build.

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

The repository contains its project plan, upstream audit, Android build-stage map, and automated validation. The Android ARM64 public shell and its native libraries compile successfully in GitHub Actions. The BC1-BC5 fallback was included in that compilation, and eight host-side output vectors against the exact pinned-upstream decoder implementation now pass. End-to-end Android texture upload, Mali-G57 rendering, visual quality, and performance remain unverified.
