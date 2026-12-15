# Android-native GTA V codegen feasibility audit

Audit date: 2026-12-15

## Result

**The current pinned ReXGlue SDK does not support building or running its code generator as an Android executable without source/build-system changes.** Do not try to launch the existing Linux host artifact on the Moto G35: it is an x86-64 Linux ELF, not an Android ARM64 executable.

This is a build-system and platform-integration blocker, not evidence that the Moto G35 is too slow. Device RAM/runtime feasibility has not yet been measured.

## Source evidence inspected

Pinned ReXGlue SDK:
- Repository: `rexglue/rexglue-sdk`
- Revision: `f5337cdc947ff6d4c4196737e2c807a48f2a1fc2`

At this revision:

1. Root `CMakeLists.txt` explicitly supports Windows, Linux, and macOS. Its platform detection sets `REX_PLATFORM` only for `WIN32`, `UNIX AND NOT APPLE`, or `APPLE`; Android is not a supported platform branch.
2. The root project unconditionally adds the runtime, filesystem, UI, input, audio, graphics, system, kernel, codegen, and CLI targets. It does not expose a codegen-only build option.
3. `src/rexglue/CMakeLists.txt` builds a CLI executable containing UI, progress reporting, codegen, init, and project scanning commands. `codegen_command.cpp` directly depends on the CLI/UI layer.
4. `src/ui/CMakeLists.txt` builds SDL3 windowing and Linux platform integration. On non-Apple Unix it requires X11-XCB and Wayland development packages. This is not an Android app build configuration.
5. `src/core/CMakeLists.txt` uses POSIX source files for Unix, which may provide a starting point for Android, but that alone does not make the full SDK or CLI Android-compatible.
6. The repository's `tools/android/build_sdk.sh` cross-compiles and installs the Android ARM64 runtime SDK. It does not build the host-side `rexglue` code generator for Android.
7. The GTA V `codegen.cmd` invokes `rexgluerd.exe --force --log-level info codegen gtav_manifest.toml`; this confirms that the existing documented code-generation invocation is a host-tool workflow.

## Required engineering work

1. Add a narrowly scoped CMake option for a headless codegen tool build. It must exclude SDL3, windowing, Vulkan renderer, audio, and unrelated application targets.
2. Separate the CLI codegen command from the current terminal UI/progress implementation. Provide a non-interactive progress reporter and Android-safe logging/console behavior.
3. Make platform detection explicitly support Android/arm64-v8a and verify every POSIX dependency used by the codegen/runtime subset against the Android NDK and API level.
4. Cross-compile the isolated tool with the pinned NDK, inspect its ELF ABI and dynamic dependencies, and run a harmless `--version`/help smoke test on the Moto G35.
5. Only after the tool launches, test manifest parsing and codegen against a small synthetic fixture (no proprietary game data).
6. Measure peak resident memory, temporary storage, duration, and process termination behavior on the 4 GB device.
7. If these pass, integrate the real user-owned installed game data through app-private storage, run the GTA V manifest codegen, then separately cross-compile generated code and compile required shaders.

## Important separation of outputs

- The current public Linux host-codegen artifact is not an Android executable.
- The Android SDK artifact contains runtime libraries; it is not the game-specific generated library.
- Code generation, compilation of generated GTA V C++, shader compilation, APK packaging, and on-device rendering are separate stages.
- The public shell build deliberately excludes `libgtav_game.so`. Do not change that policy by uploading game-derived code or assets to public CI artifacts.
- The user's Disc 1, Disc 2, and TU27 must remain on-device/private. Do not ask for them to be committed, attached to public Actions artifacts, or sent to this audit workflow.

## Acceptance criteria for the first Android codegen milestone

- A dedicated Android ARM64 codegen executable builds reproducibly from pinned sources.
- The executable starts on Android 15 / arm64-v8a and prints its version.
- A synthetic fixture manifest completes without accessing game data.
- Logs include exit status, elapsed time, peak memory, and temporary storage usage.
- No claim is made that GTA V has been generated, compiled, or rendered until the later game-specific stages pass.
