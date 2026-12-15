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


## Follow-up: actual runtime requirements of PPC codegen (2026-12-15)

The pinned implementation was inspected beyond its CMake graph. This changes the extraction plan: **the PPC generator genuinely uses selected Xbox runtime services to load and analyze XEX files.** It is not a standalone parser that can simply be linked against filesystem utilities.

Verified source behavior at SDK revision `f5337cdc947ff6d4c4196737e2c807a48f2a1fc2`:

- `src/codegen/project_recompiler.cpp` constructs `rex::Runtime(gameRoot)`, calls `Runtime::Setup` with `kernel::InitializeKernel` and `tool_mode=true`, loads the entrypoint through `Runtime::LoadXexImage`, and loads dependent DLLs through `KernelState::LoadUserModule`.
- It then obtains the runtime export resolver and constructs `BinaryView` instances from loaded XEX modules before invoking the analysis/emission pipeline.
- `src/system/runtime.cpp` confirms that tool mode skips GPU initialization only. It still initializes memory, export resolver, function dispatcher, VFS, kernel state, and the requested kernel initialization callback.
- `src/kernel/kernel_init.cpp` registers XAM applications and loads xboxkrnl, XAM, and XBDM modules. These are part of the current analysis environment, not merely CLI decoration.
- `ProgressReporter* reporter` is optional: the project recompiler explicitly returns early from binary-info reporting when it is null, and its options allow a headless caller. This removes the need for the terminal spinner, but does not remove the XEX/runtime dependency.

### Revised extraction boundary

Do not attempt to replace `Runtime` with a thin file reader or remove `rexruntime` from `rexcodegen` without preserving XEX loading, kernel export registration, module loading, memory mapping, VFS, and export resolution. Doing so would silently invalidate the analysis inputs or fail at link/runtime.

The viable first slice is now:

1. Separate the *orchestration/CLI* layer from the reusable codegen service, with a null or logcat-backed `ProgressReporter`. Preserve the current `Runtime(tool_mode=true)` behavior initially.
2. Build and run that headless service on Linux first using a synthetic XEX/manifest fixture. This verifies that removing CLI UI did not change XEX loading or generated output.
3. For Android, create an explicit `tool_mode` runtime dependency profile. Keep memory, VFS, kernel state, XEX/UserModule loading, kernel export registration, and export resolution; exclude only facilities proven unused by the codegen path (GPU/presentation, audio, input, windowing, and interactive UI).
4. Prove the profile with symbol/link audits and the same fixture before enabling Android CMake. SDL3 must not be removed merely because GPU initialization is skipped: the current `rexruntime` target links it publicly and other runtime/kernel objects may still reference it.
5. After a successful Android synthetic test, measure peak memory and temporary storage on the Moto G35 before attempting any game-specific generation.

This is a narrower and safer target than “codegen without runtime”: **headless XEX-analysis runtime, without the interactive emulator presentation stack**. It is still not implemented or built; this section records verified requirements, not a passing test.

## Upstream v0.5.0 discovery and revised feasibility (2026-12-15)

The earlier conclusion above is valid only for the pinned SDK/upstream revisions. A newer upstream implementation now exists and supersedes the idea that the on-device pipeline must be designed from scratch.

### Verified upstream delta

- GTA V Recomp upstream tag: `v0.5.0`.
- This repository's upstream pin: `2a76184f563e4b604a88bea8eeed1334e77f3220`.
- GitHub compare reports the v0.5.0 tag is **147 commits ahead**, with the old pin as the merge base.
- The v0.5.0 Android release notes explicitly state that the APK carries ReXGlue codegen, Clang, LLD, XenosRecomp and DXC, and performs the user's game build on the phone.
- The release notes report a complete test on a Galaxy S23 FE: 811/811 generated files matched the reference build, the game library linked, and the game reached the open world.
- The release APK is a clean public shell/tool package. The generated game library, copied game data and translated shaders are created in the user's private app storage and must not be shared.

### Concrete implementation found

The upstream v0.5.0 source contains the missing pieces:

1. `SetupActivity.nativeBuildGame(...)` invokes the JNI build after the data install/adoption check.
2. `gtav/src/android_setup_jni.cpp` calls `loader::RunAndroidOnDevice(...)`.
3. `loader/src/install.cpp` runs the same staged pipeline: codegen, generated-source reference/hash validation, ARM64 Android C++ compilation, and LLD link to the app-private `libgtav_game.so`.
4. The APK carries executable tools under its native-library directory (ReXGlue, Clang, LLD, XenosRecomp, DXC) plus a clean-room build kit containing manifests, reference hashes, freestanding headers, interface names, SIMDe and compiler headers. The kit does not contain generated game code.
5. `BuildService.java` holds a foreground service and partial wake lock while setup runs.
6. The setup build directory is under app-private internal storage, not shared/FUSE external storage; the temporary build tree is removed after a successful link.
7. The codegen output is checked against the upstream reference hashes before compilation. A successful compiler exit alone is not treated as sufficient validation.

### Important correction about memory

The upstream implementation does not blindly compile every file at once. Its Android job-count calculation reads `MemAvailable` from `/proc/meminfo`, reserves 1536 MB for the app/system, and estimates 384 MB per concurrent Clang job. The source comments report an average generated source compile around 133 MB on the S23 FE, but that is not a worst-case guarantee. The LLVM cross-build script separately warns that linking Clang itself can require about 4 GB on the build machine; this is not the same as the on-device game compile.

This adaptive scheduler is a useful starting point for a 4 GB phone, but it does **not** establish that the Moto G35 can complete the build. We still need device measurements for available RAM, largest translation unit peak memory, linker peak memory, thermal throttling, and free storage. The upstream release's published device baseline is Snapdragon 845 or newer, and its tested phone is a Snapdragon 8 Gen 1; the Moto G35's Unisoc T760 / Mali-G57 is outside that tested baseline.

### What is and is not reusable for the Mali edition

- Reusable in principle: on-device codegen orchestration, reference verification, Clang/LLD process management, app-private build directories, foreground service/wake lock, cancellation and logs.
- Must be reconciled with our existing fork: upstream's v0.5.0 source patches, SDK version, Android package layout, JNI method signatures, CMake targets, manifest and installer API. Our source-preparation script still pins the older upstream revision and older SDK; changing only the pin is unsafe until both downstream patches are checked against the new tree.
- Not reusable as-is: Adreno-specific shader translation/fixes and Adreno assumptions. Our Mali shader path must remain tied to the Mali-G57 Vulkan capabilities and the Plume/Mali validation already performed.
- Still separate: game data install, code generation, generated C++ compile/link, shader translation, APK packaging and actual gameplay. Passing one stage does not prove the next.

### Revised integration sequence

1. Move the downstream source workspace to a dedicated migration branch and compare the v0.5.0 source/SDK/XenosRecomp/Plume revisions against our existing pins.
2. Rebase or port the Mali-specific patches, rejecting any Adreno-only shader changes that would replace the Mali path.
3. Integrate the upstream on-device codegen/compile flow behind a feature gate; retain the existing game-pack route until the new path is validated.
4. Build a public APK containing only clean-room tools and reference metadata. Keep all user game inputs and all game-derived outputs private to the phone.
5. First run tool/version and synthetic fixture tests on Android; then measure RAM/storage with no game data; only then attempt the user's local game files.
6. Validate the resulting ARM64 game library and shader path independently, then attempt launch. Do not label the project playable until it reaches the game world.

### Current status after this audit

**Architecture feasibility: confirmed upstream. Integration into this Mali fork: not yet done. Moto G35 full build: untested.** No GTA V game code, game data, shader output, or private pack has been generated or uploaded by this audit.

### Additional renderer compatibility finding: Mali feature gate

Upstream issue #59 documents a Mali-G615 device that successfully built the game library but failed when the Vulkan renderer rejected the device for lacking `vertexPipelineStoresAndAtomics`. Upstream commit `c95edec87680ba1062ff796c27bc27eed57ff0cf` later changed the Android feature gate so the native renderer can start without that feature; the emulated-GPU memory-export path is skipped in that mode. The attempted v0.6.0 APK was subsequently pulled back because its shader translator could not start, so that APK is not a validated solution.

Our Moto G35 Vulkan report did not include a value for `vertexPipelineStoresAndAtomics`. The existing Plume smoke tests prove Vulkan instance/device creation and COPY/texture transfer only; they do not prove the full ReX/Xenos renderer can initialize. Before a game launch test, add this feature to the device diagnostic and separately validate the native renderer's feature requirements. Do not enable the upstream bypass without confirming the runtime is using the native-renderer path and that no required emulated-GPU draws are lost.

### Moto G35 storage report (user confirmed 2026-12-15)

The user reports **219 GB free** on the Moto G35. This exceeds the upstream estimate of approximately 40 GB free for the disc-image installation path. Storage capacity is therefore not the current blocking constraint, subject to Android reporting enough space in the app's internal data volume (the installer uses app-private internal storage, which can differ from a general storage screen if the device partitions/app quota differ).

The remaining major device risk is 4 GB RAM and the untested Unisoc T760/Mali-G57 combination. The build must measure `MemAvailable` at runtime, start with one Clang job, cap temporary storage, checkpoint stages, and record peak RSS / linker outcome before attempting a full user-data build.

### Migration workspace

Created Git branch `migration/upstream-v0.5.0-android-build` from main commit `7b1ba4c158fc170355d29ed87bf9944a8df8a9bb`. This branch is reserved for comparing and porting the upstream v0.5.0 Android build pipeline without destabilizing the current main branch. No game files are present in this branch.

### Exact Android release source pin correction (2026-12-15)

A closer check of the official Android v0.5.0 release notes identifies the exact source used to build the APK: commit `51d0fea` on the upstream `max-perf` branch. The documentation-only tag `v0.5.0-android` points to this release information. This is **110 commits ahead** of our old upstream pin `2a76184f563e4b604a88bea8eeed1334e77f3220`. The generic upstream tag `v0.5.0` is 147 commits ahead, but it is not the exact source revision named by the Android release notes. Use `51d0fea` as the Android migration target, not the generic tag.

The exact Android source at `51d0fea` confirms:
- `Installer::RunAndroidOnDevice` validates the required tools, loads reference hashes, runs codegen, checks all generated files, compiles and links the game library, then removes the temporary build directory.
- `JobCount` reads `MemAvailable`; on Android it estimates 384 MB per concurrent compiler job after reserving 1536 MB. On a 4 GB phone this should usually clamp to one job, but the largest source file and final link can still exceed available memory.
- The build is staged under app-private internal storage, and the generated game library is made read-only after a successful build.
- The Android release's `make_kit.sh` and `install.cpp` contain explicit Adreno assumptions. In particular, the kit rewrites `shader_common.h` for Adreno compiler limitations, while the runtime backend comments tune formats/behavior for the Snapdragon 8 Gen 1 Adreno GPU. Those edits must not be imported wholesale into our Mali renderer.

### Migration audit automation

Added `scripts/audit-upstream-v050-android.sh` and workflow `.github/workflows/android-v050-migration-audit.yml` on this migration branch. The workflow clones only public source at `51d0fea` and checks whether the two existing downstream patches (Android BC decode and portable build environment) apply cleanly. It does not compile native code, download game files, create a game pack, or upload game-derived content.

The audit has not yet been run. A passing patch check is only a compatibility gate; it does not prove the SDK dependency patch, Mali renderer, APK packaging, or on-device code generation works.
