# Android launcher integration: implementation findings

Audit date: 2026-12-14

## Verified source boundary

The pinned GTA V Recomp source revision used by this repository is
`2a76184f563e4b604a88bea8eeed1334e77f3220`.

At that exact revision:

- `tools/android/app/java/com/gtavrecomp/app/SetupActivity.java` is the Android setup screen.
- `gtav/src/android_setup_jni.cpp` exposes `SetupActivity.nativeInstall(home, expected, disc1, disc2, tu)`
  and `nativeIsDataInstalled(home)`.
- The JNI installer calls the shared GTA V `loader::RunDataInstall`; it is already GTA V-specific.
- `SetupActivity` currently has four picker slots: a game pack ZIP, Disc 1, Disc 2, and TU27.
- The pack contains the user's generated `libgtav_game.so`, SPIR-V shader files, `expected.txt`, and `pack.txt`.
  The Java setup checks the pack's shell hash before installation.
- The native installer receives only the three disc/TU file descriptors after the pack has been unpacked.
  It does not generate the game library.

This confirms that replacing Liberty's GTA IV installer is unnecessary. The GTA V source already
has its own native installer and Android setup activity. Liberty is only a UI/lifecycle reference.

## Why simply removing the ZIP picker is not a valid implementation

The public/release APK deliberately contains no generated GTA V game code. It contains the runtime
shell and `libgtav_setup.so`; the game-specific `libgtav_game.so` is generated separately.
The launcher cannot start the game if the generated library and matching shaders are absent.

At this pinned revision, removing the pack control would only hide a required input. It would not
create `libgtav_game.so`, would not produce the shader set, and would leave the install unable to
launch. Do not merge such a UI-only change.

## Viable routes to the requested three-file experience

The target UX (select Disc 1, Disc 2, TU27 only) is possible only if the game build is completed
before the user reaches the setup screen, or if the APK itself performs the code generation and
compilation after those three files are selected.

1. **Private prebuilt APK route:** a trusted build machine receives the user's own game inputs,
   generates the game library and shaders, and produces a per-user APK containing those outputs.
   The APK must remain private to that user. The ISO/TU inputs, generated library, shaders, and
   resulting APK must never be committed to this public repository, attached to public CI artifacts,
   or published as a public release.
2. **On-device build route:** the app takes the three files and performs code generation, native
   compilation, and shader compilation on the phone. This avoids a separate ZIP but is the heavy
   phone compilation route the project is trying to avoid; it is not suitable to promise on the
   Moto G35 without a measured memory/runtime feasibility test.
3. **User-controlled private build service:** a private runner/build machine accesses the user's
   own files through a private, temporary input channel, builds a per-user result, and returns it
   privately. This requires a separately provisioned private input/output service; the current
   public repository workflows do not provide one.

A normal public GitHub Actions run cannot access files that exist only on the user's phone. Adding
a workflow_dispatch button does not solve that missing input. Do not ask the user to put ISOs,
title updates, extracted game data, generated game code, or shaders in this public repository.

## Next safe implementation steps

- Keep the existing working four-input setup until an end-to-end replacement exists.
- Build a source-level map of the current GTA V SetupActivity, JNI installer, GameActivity handoff,
  shell hash check, and APK packaging.
- Define a private build input/output channel before implementing any remote game-code build.
- Only then change the launcher to show the three disc/TU selectors and consume the already-built
  per-user runtime from the private result.
- Preserve the upstream GPL-3.0 notices and review the repository's licensing before copying or
  adapting Liberty source files. Do not copy Liberty's GTA IV engine or installer.

## Validation required before claiming completion

- APK contains the intended GTA V runtime for that user's matching shell, not GTA IV binaries.
- The three selected user files pass GTA V's own native installer validation.
- No separate pack selection is shown.
- The game library and shader files are present in app-private executable storage.
- Fresh install, interrupted install/resume, invalid inputs, relaunch, Vulkan startup, and Mali-G57
  rendering are tested on the target phone.
