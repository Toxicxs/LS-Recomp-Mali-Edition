# Experimental on-device compiler path

Status: experimental build stage; not yet integrated into an APK.

## What this workflow does

`.github/workflows/android-on-device-llvm.yml` builds the pinned upstream LLVM 19.1.5
Clang and LLD binaries for Android `arm64-v8a` using the pinned Android NDK.
It uses two build jobs and checks runner memory before the expensive link stage.
The binaries are uploaded as a short-lived GitHub Actions artifact.

## What it does not do

- It does not receive or process game discs, title updates, extracted files, or game code.
- It does not create `libgtav_game.so`, the game shaders, or a playable APK.
- It does not yet bundle Clang/LLD into the Android app or invoke them from the setup screen.
- A successful CI build only proves that the Android-targeted compiler executables were built;
  it does not prove they run correctly on the Moto G35 or fit its available memory.

## Next gates

1. Verify the binaries' Android ABI and dynamic dependencies.
2. Add a small app-private compiler self-test that executes Clang and LLD from the APK's native
   library directory, with a tiny generated C++ source file unrelated to game content.
3. Measure peak memory, elapsed time, process exit status, and output integrity on the Moto G35.
4. Only if that test passes, connect the compiler to the actual GTA V code-generation/build flow.
5. Keep the existing Game Pack input until code generation, native compilation, and shader
   generation are all implemented and verified end to end.

The upstream build script estimates roughly 1.5 GB RAM per compilation job and around 4 GB
during Clang linking. The phone has not been proven capable of completing this workload.
