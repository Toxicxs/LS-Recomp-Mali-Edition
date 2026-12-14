# Liberty-to-GTA-V Android adaptation: source audit

Audit date: 2026-12-14

## Repositories and pinned source inspected

- This project: `Toxicxs/LS-Recomp-Mali-Edition`, branch `main`.
- GTA V upstream: `andrewnakas/gtav-recomp`, commit `2a76184f563e4b604a88bea8eeed1334e77f3220`.
- Liberty reference: `prollynotzjay/ZMOD-Liberty`, branch `mali-dimensity-8400`.

## Findings

### What Liberty contributes architecturally

The Liberty Android app separates:
- `LauncherActivity`: navigation, game status, source selection, driver/settings UI, progress and user feedback.
- `Installer`: Android document handling and JNI calls into Liberty's native installer.
- `LibertyActivity`: SDL game process and runtime setup.

Its installer calls Liberty-specific native entry points (`nativeInspect`, `nativeInstallState`, `nativeInstall`) and writes a Liberty-specific installation layout. Those native functions and data formats are not compatible with GTA V. The UI behavior can be independently reimplemented, but Liberty's game installer/runtime must not be substituted for GTA V.

### What GTA V already provides

At the pinned GTA V upstream commit:
- `tools/android/app/java/com/gtavrecomp/app/SetupActivity.java` is the setup UI.
- `tools/android/app/java/com/gtavrecomp/app/GameActivity.java` is the SDL runtime Activity.
- `tools/android/app/AndroidManifest.xml` declares both Activities.
- `tools/android/build_apk.sh` packages the APK.

The existing setup native interface is GTA V-specific:
`nativeInstall(home, expected, disc1, disc2, tu)`.

The setup screen currently has four inputs:
1. Android Game Pack ZIP;
2. Disc 1;
3. Disc 2;
4. TU27.

The Game Pack import installs `libgtav_game.so`, `expected.txt`, `pack.txt`, and generated SPIR-V shaders. The public shell APK deliberately omits `libgtav_game.so`; its `libmain.so` is a shim and `libgtav_fast.so` is the clean public shell. Consequently, simply deleting the Game Pack row would leave the public APK without the generated game implementation and required expected-file metadata.

The developer APK layout differs: it contains the generated game implementation in `libmain.so` and bypasses the release setup screen. That is the relevant architectural model for a future APK with game code integrated, but it must be built from the user's own game inputs in a private build process.

## Implementation decision

Do not copy Liberty's GTA IV native libraries, JNI installer, generated game code, game assets, or GPU renderer into this repository.

Do not remove the Game Pack requirement from the public-shell SetupActivity until a verified GTA V game implementation and the matching expected-file metadata are bundled into a private developer APK.

The safe implementation sequence is:

1. Keep the existing public shell unchanged and working.
2. Independently implement the Liberty-style Android launcher experience against GTA V's own runtime and installer contracts.
3. Create a private developer-build pipeline that obtains GTA V generated outputs only from the user's own authorized local build inputs or a private user-controlled artifact; never upload ISOs, extracted game files, generated proprietary code, shaders, or game-derived metadata to a public repository or public artifact.
4. Integrate the generated GTA V library and matching install metadata into the private APK.
5. Only then change the UI to request Disc 1, Disc 2, and TU27 alone.
6. Verify the APK contains the correct GTA V runtime, installs the three user-provided sources, launches, and renders on the Mali-G57 device.

## License gate

The inspected Liberty repository includes GPL-3.0 licensing. This project does not currently declare a repository license. Until the project's licensing is clarified and GPL-3.0 obligations are reviewed, Liberty is an architectural reference only; no Liberty source files are copied.

## Current status

This audit is documentation only. It does not change the existing launcher, installer, native runtime, or APK build. No game-derived data or binaries are added.
