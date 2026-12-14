# Android launcher integration plan

## Goal

Use the Android application structure of ZMOD Liberty as an architectural reference for a GTA V Recomp Android application, while keeping this repository's GTA V Recomp engine, source pins, Mali work, and build pipeline as the authoritative game implementation.

The target installation flow is the user's own Xbox 360 Disc 1, Disc 2, and TU27 files. The public APK must not contain or distribute game images, extracted game data, generated game code, shaders, or other proprietary game assets.

## Important separation

Liberty is an Android port of the Xbox 360 version of GTA IV. Its game-specific native engine, generated code, exports, memory layout, and installer are not compatible drop-in components for GTA V.

Potentially reusable *application-layer concepts* include:

- Android launcher navigation and settings presentation;
- Storage Access Framework (SAF) document selection and persisted URI permissions;
- install progress, validation/error reporting, and app-private storage management;
- lifecycle handling, controller/input plumbing, and log collection;
- Gradle/Android packaging patterns, subject to dependency and license review.

GTA V-specific components must remain GTA V implementations:

- GTA V Recomp-generated native game code and its entry points;
- GTA V disc 1/disc 2/TU27 validation and extraction/install logic;
- GTA V runtime, platform glue, and Vulkan renderer;
- Mali-G57 compatibility changes and texture handling already maintained here.

Do not rename or substitute Liberty's GTA IV native libraries as if they were GTA V libraries.

## License and provenance gate

The inspected ZMOD Liberty repository declares GPL-3.0. This repository currently has no declared repository license. Before copying or adapting any Liberty source files (rather than independently implementing equivalent application behavior), determine the project's intended license and verify GPL-3.0 compatibility, preserve required copyright/license notices, and include corresponding source and notices as required.

Until that review is complete, use Liberty only as a behavioral and architectural reference. Do not copy its game-specific code, generated files, assets, binaries, or signing material.

## Integration stages

1. **Inventory this repository's Android shell.** Map its launcher Activity, layouts/resources, SAF picker, JNI bridge, installer contract, and release-shell detection.
2. **Inventory Liberty's application layer.** Separate Java/Kotlin UI and Android lifecycle code from GTA IV-specific JNI and native engine code. Record file paths and dependencies; do not import the GTA IV engine.
3. **Define GTA V contracts.** Specify the Activity-to-native interface for selecting Disc 1, Disc 2, TU27, validating them, reporting progress, and starting the GTA V runtime.
4. **Adapt the launcher.** Implement the desired launcher and storage UX against the GTA V contracts, retaining the existing working shell behavior until the replacement passes tests.
5. **Integrate the GTA V runtime.** Build the GTA V Recomp native target and Mali renderer in CI. The launcher must load the GTA V library, not Liberty's GTA IV library.
6. **Validate incrementally.** Run Android structure checks, host codegen, native ARM64 build, APK packaging/signing, then device tests for selection, invalid-file errors, installation, launch, Vulkan rendering, and logs.

## Build and distribution rules

- Keep generated GTA V code, shaders, and all game-derived data private and out of public commits and public CI artifacts.
- Public workflows may build and publish only a verified clean shell that contains no proprietary game-derived output.
- Do not claim the APK is a complete playable build until the GTA V native runtime is integrated and launch/render tests pass on a device.
- Keep existing validated Mali texture-decoding and Vulkan diagnostic work intact.
