# Android dependency pins and build inputs

Audit date: 2026-12-15

## Primary source

| Component | Revision | License |
|---|---|---|
| GTA V Recomp Android source | upstream Android tag `v0.5.0-android`, commit `0b0850623c7f24cefd6081a18d1df3996ee167cf` | GPL-3.0-or-later |

The reproducible source input is the official complete v0.5.0-android source archive:

- URL: https://github.com/andrewnakas/gtav-recomp/releases/download/v0.5.0/gtav-recomp-src-v0.5.0-android.tar.xz
- SHA-256: `f0b17693a2d4e19db1f0dad0f5e18281e8c4ad0fd9aa95cfe44aaedf9ce1cc9e`

Unlike the GitHub source tree alone, this archive includes the exact ReXGlue SDK, Plume,
XenosRecomp and recursive submodule sources used for the v0.5.0-android release. Its generated
`SOURCE.txt` records each dependency revision. The archive contains source only, not the
player's discs, title update, generated game code, game library, shaders or saves.

## Included dependency versions

- ReXGlue SDK: v0.10.0 (the version required by the v0.5.0-android project).
- Plume: exact revision recorded in the archive's `SOURCE.txt`.
- XenosRecomp: exact revision recorded in the archive's `SOURCE.txt`.
- LLVM: 19.1.5 source, built for Android arm64 by `tools/android/build_llvm.sh`.
- DirectX Shader Compiler: upstream commit `416fab6b5`, built by `tools/android/build_dxc.sh`.

Do not combine the v0.5.0-android primary source with the older independently pinned dependency
revisions from the previous source bootstrap. The upstream dependency patches changed
substantially between the old primary revision and v0.5.0-android. Use the matching archive and apply
the patches shipped inside it.

## Reproducible source preparation

Run:

```bash
NATIVE_FIVE_WORKSPACE=/path/to/new-workspace bash scripts/prepare-android-sources.sh
```

The script downloads the official source archive, verifies its SHA-256, extracts the exact
dependency set, restores the directory layout expected by upstream CMake, applies the three
upstream dependency patches, and then applies the three downstream Android/Mali patches.

It refuses to overwrite an existing workspace. It downloads and prepares source only; it does
not access game files and does not compile anything.

## Android toolchain inputs

- Android ABI: `arm64-v8a`
- Native Android API target: API 30
- NDK: r29, version `29.0.14206865`
- Build system: CMake + Ninja
- C++ standard: C++23 for the SDK/game targets where configured upstream
- Java: 17
- Android platform/build-tools expected by APK packaging: 36 / 36.0.0
- APK release layout carries the on-device tools (ReXGlue codegen, Clang, LLD,
  XenosRecomp and DXC) plus a clean-room build kit. The user's game library is generated
  later in app-private storage on the phone.

The upstream shell scripts assume `~/android-tools/env.sh`. Downstream patch 0002 replaces
that maintainer-local path with `tools/android/env.sh`, explicit SDK/NDK variables and a
configurable debug keystore. It also prevents Java compilation failures from being ignored.

## Downstream Mali patches

- `patches/0001-android-bc-texture-decode.patch`: enables the existing BC1-BC5 CPU decoder
  path on Android and keeps decoded BC1 textures in RGBA8. BC4/BC5 use R8/R8G8. This is
  required because the target Mali-G57 reports `textureCompressionBC = NO`. It does not add
  BC7 support or claim visual correctness for every in-game texture.
- `patches/0002-portable-android-build-environment.patch`: makes the Android build scripts
  portable and makes APK packaging fail on Java compilation errors.
- `patches/0003-android-mali-shader-compatibility.patch`: keeps Mali's native shaderInt64 and
  R16G16B16A16_UNORM support instead of applying Adreno-only workarounds.

## Target-device limitations that remain open

The Moto G35 target is Unisoc T760 / Mali-G57 MC4, Android 15, 4 GB RAM. It is outside the
upstream published Android baseline (Snapdragon 845 or newer) and differs from the Galaxy S23
FE used for the upstream v0.5.0-android on-device build test.

The target reports `vertexPipelineStoresAndAtomics = NO`, while the upstream Vulkan renderer
requires that feature for GPU emulation parity. Do not bypass the requirement by simply
pretending the feature exists. A correct fallback or renderer alternative must be designed
and validated before claiming the game can launch on this GPU.

The upstream Android shader translation code contains Adreno-specific transformations. The
Mali path must be audited before reusing those transformations unchanged.

## Validation gates

1. Verify the official source archive checksum and all upstream/downstream patch applications.
2. Verify the source tree includes `SetupActivity.nativeBuildGame`,
   `android_setup_jni.cpp` and `loader::RunAndroidOnDevice`.
3. Build the release-layout ARM64 APK with the on-device compiler/tool kit.
4. Inspect and adapt the Adreno shader path for Mali.
5. Resolve the missing Vulkan feature requirement without unsafe feature spoofing.
6. Test setup, code generation, native compilation, shader translation and renderer startup
   on the Moto G35. Keep all game-derived inputs and outputs on the user's device.

A successful source preparation, CI build or APK package is not proof that the user's game
pack was generated or that the game is playable on Mali-G57.
