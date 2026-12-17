# Android on-device compiler progress and diagnostics

## What the setup screen reports

The Android setup screen receives progress from the real native Clang worker loop. The C++ callback reports:

- completed translation units and the total source-file count;
- the currently active generated/source .cpp file;
- monotonic elapsed time for the C++ compile stage;
- a five-second heartbeat while a compiler child process is still running.

The UI derives its percentage from completed / total. It does not animate or invent progress inside a file. The remaining-time value is an estimate based on the average duration of completed files and is deliberately unavailable until enough files have completed.

## Long-file and stall diagnostics

A source file can legitimately take a long time. If the completed-file count has not advanced for five minutes while a source is still active, the UI displays a qualified warning that the file is taking a long time. This is not presented as proof of a deadlock: the child process may still be compiling.

The current file and elapsed time continue to refresh from the native heartbeat. Compiler output is retained in the app-private data/logs/build.log; per-source compiler logs are kept when that source fails. The setup screen exposes a technical-log toggle and displays the latest 40 callback lines.

## Scope and validation

The callback is additive to InstallUi, with a default no-op implementation so non-Android callers keep their existing behavior. The Android JNI bridge forwards telemetry to SetupActivity.

prepare-android-sources.sh applies the patch to the exact pinned upstream source bundle and runs test-android-build-progress.py. The APK workflow repeats the regression check and then compiles the native Android setup library and Java app. A successful CI build validates the instrumentation compiles; device-side timing and ETA accuracy still need observation during a real game build.

No game files, disc images, title updates, generated game code, or compiler outputs are added to this repository or uploaded as CI artifacts.


## Safe incremental reuse after interruption

The Android build workspace stays in app-private storage when a build fails or is cancelled. On retry, the installer checks every expected generated C++ file against both the pinned SHA-256 and expected size manifest before reusing the generated directory. A complete match skips the expensive ReXGlue code-generation stage; a missing, partial, modified, or mismatched generated file invalidates the cache and triggers a clean codegen pass. The normal generated-file verification still runs before compilation.

A successful build removes the temporary build workspace as before. No generated game code or object files are uploaded to GitHub or included in the APK. This first safe cache layer reuses validated generated C++; it does not yet reuse compiled object files, which require a complete compiler, flags, and include-dependency fingerprint before they can be trusted.

The incremental-cache regression test also verifies that the only build-directory cleanup in the Android build path occurs after a successful link; failed and cancelled attempts therefore retain the workspace for the next validated retry.
