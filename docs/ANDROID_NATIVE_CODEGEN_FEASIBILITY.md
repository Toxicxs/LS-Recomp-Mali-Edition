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

## Additional dependency findings (verified from CMake at the pinned revision)

The headless split is larger than a single platform flag:

- `src/rexglue/CMakeLists.txt` builds the CLI with `ui/ui.cpp` and `ui/progress.cpp` directly.
- `src/rexglue/commands/codegen_command.cpp` depends on that UI progress layer.
- `src/codegen/CMakeLists.txt` links `rexcodegen` to `rexruntime`.
- `src/system/CMakeLists.txt` builds `rexruntime` and links SDL3 publicly.
- `src/kernel/CMakeLists.txt` adds kernel/XAM sources to `rexruntime` and links `rexui`, `rexaudio`, `rexinput`, and ImGui.
- `src/ui/CMakeLists.txt` selects the GNU/Linux surface implementation for every non-Windows, non-Apple platform and requires X11-XCB plus Wayland on non-Apple Unix. That is not a valid Android surface configuration.
- `src/audio/CMakeLists.txt` and `src/input/CMakeLists.txt` also link SDL3.

Therefore, adding only `ANDROID` to the root platform-detection `if()` would be incorrect: the configure step might advance, but the codegen dependency graph still drags in the emulator runtime, SDL, UI, audio, input, and Linux-specific surface/dependency logic.

## Required engineering work

1. Refactor the codegen command into a headless executable target that does not include terminal UI or interactive init/test commands.
2. Split the manifest/codegen implementation from the current runtime-linked library. Identify the smallest reusable codegen dependency set; do not link the complete emulator runtime merely to translate PPC binaries.
3. Keep host-only UI and emulator targets out of the Android codegen CMake graph. Add an Android-specific platform definition only after the target graph is genuinely headless.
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


## Follow-up dependency-graph inspection (2026-12-15)

The pinned source was re-read at the exact revision above. The important concrete dependency chain is:

```
rexglue executable
  -> codegen_command.cpp
     -> rexui CLI progress/manual-review widgets
     -> project_scan/template_utils helpers
     -> rexcodegen
        -> rexruntime (PUBLIC link)
           -> SDL3
           -> kernel/XAM sources
           -> rexui + rexaudio + rexinput + ImGui
```

This confirms that a small CMake switch around the existing `rexglue` executable is not a valid headless port. Even though `rexcodegen` contains the PPC analysis/emission implementation, its public dependency on `rexruntime` currently pulls in emulator runtime facilities and SDL3.

### Correct extraction boundary

The first engineering slice should be a new headless library/target, not an Android port of the existing CLI:

1. Extract the manifest loading, project recompiler invocation, generated-glue refresh, and SDK-version stamping from `codegen_command.cpp` into a UI-free implementation unit.
2. Replace `ui::ProgressView` with a minimal `IProgressReporter` implementation that writes structured progress to Android logcat/stdout; replace manual-review and key/value widgets with plain log messages.
3. Keep `project_scan` and interactive init/test commands out of the headless target unless the extracted code proves they are required.
4. Audit every symbol referenced by `rexcodegen` from `rexruntime`. Split common filesystem/logging/platform utilities from emulator-only runtime code before attempting to remove SDL3. Do not simply remove the link: unresolved symbols would be expected.
5. Add a host Linux headless target first and run the same synthetic-manifest fixture on CI. Only after that passes should the Android toolchain be enabled for the exact same target.
6. The Android executable must use app-private input/output directories and must not accept arbitrary public artifact uploads containing game-derived outputs.

### Why no Android target was committed in this pass

The current SDK CMake files define `rexcodegen` as depending on `rexruntime`, and `rexruntime` is a shared library containing the kernel/XAM runtime with SDL3 and emulator subsystem links. The command source also directly instantiates UI types. A downstream-only CMake target cannot safely detach these dependencies without upstream source changes and a verified symbol-level dependency audit.

Creating an `ANDROID` platform macro or a placeholder executable would produce a misleading milestone: it would not perform the actual PPC-to-C++ generation. The next code change therefore belongs in a maintained ReXGlue source patch/fork, beginning with the UI-free command extraction and runtime dependency split. No Android codegen binary or GTA V game output is claimed by this audit.
