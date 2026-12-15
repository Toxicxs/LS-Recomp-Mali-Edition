# Android ARM64 build-stage map

Audit baseline: 2026-12-09

## Pinned upstream revisions reviewed

These are review references, not copied source trees:

| Role | Repository | Reviewed commit | License metadata |
|---|---|---|---|
| Primary Android/recompilation base | https://github.com/andrewnakas/gtav-recomp | `2a76184f563e4b604a88bea8eeed1334e77f3220` | GPL-3.0 |
| Android/Mali research reference | https://github.com/prollynotzjay/ZMOD-Liberty | `8c60674735e483740986374e07ff3542ba7d41be` (`mali-dimensity-8400`) | GPL-3.0 |
| Android UI/input reference | https://github.com/XHYN-PH/XHYN-IV-recomp | `025986db1a24aec73ebccc60aac4c235fd820da4` | GPL-3.0 |

The primary source is the only planned foundation for game-specific runtime and renderer code. The other projects are reference material only. Their engines/renderers are for a different game and are not drop-in replacements. Review each dependency's own license before any code is adapted.

## Verified primary Android files

- `tools/android/build_sdk.sh` — configures, builds, and installs the Android ReXGlue SDK.
- `tools/android/build_game.sh` — configures and builds the Android native target.
- `tools/android/make_spirv.sh` — translates the user's local shader cache.
- `tools/android/build_apk.sh` — packages the Android application.
- `tools/android/make_shell.sh` — prepares the public shell layout and checks that game functions are not embedded in the shell.
- `tools/android/build_llvm.sh` — optional on-device LLVM toolchain build; high memory cost.
- `tools/android/app/AndroidManifest.xml` and `tools/android/app/java/` — Android app manifest and Java activities.

## Build stages and current blockers

### Stage A — Source preparation (validated in CI)

The primary repository's Android scripts expect a local `rexglue-sdk/` checkout and a host-side SDK/codegen tool. The root source tree does not include a `.gitmodules` file or a checked-in `rexglue-sdk/` directory. Exact dependency revisions, observed licenses, and upstream patch files are recorded in [ANDROID_DEPENDENCY_PINS.md](ANDROID_DEPENDENCY_PINS.md).

The script `scripts/prepare-android-sources.sh` creates an isolated workspace, checks out the pinned primary/dependency revisions, initializes recursive submodules, and applies the upstream and downstream patches. It completed successfully in the Android ARM64 public-shell workflow on 2026-12-09; the pinned host-side codegen artifact was also restored and validated.

### Stage B — Android SDK cross-build

Script: `tools/android/build_sdk.sh`

Observed configuration:
- Android ABI: `arm64-v8a`
- Android API level: 30
- Android NDK: script reads `ANDROID_NDK_HOME`
- C++ standard: C++23
- CPU flags: ARMv8.2-A plus LSE/RCPC/dot-product features
- CMake generator: Ninja

**Validation:** the pinned Android SDK artifact was restored successfully by the public-shell workflow. This validates the clean shell toolchain path; it does not by itself establish full game compatibility.

### Stage C — Android native target

Script: `tools/android/build_game.sh`

It uses the NDK CMake toolchain, `arm64-v8a`, API 30, and the SDK installed in Stage B. The CMake project also invokes host-side code generation for cross builds, so a host `rexglue` executable must be built and discoverable.

**Validation:** Android ARM64 CMake configuration and shell-library compilation passed in workflow run `48344240931`. The public shell checks also confirmed that generated game functions were absent. This is not a complete game build.

### Stage D — Shader preparation (Mali work required)

Script: `tools/android/make_spirv.sh`

The inspected script explicitly describes Adreno-specific shader compiler workarounds. It must not be treated as a Mali-G57 shader pipeline.

Before enabling this stage for Mali:
- inspect the primary renderer's Vulkan feature requirements;
- obtain Vulkan device properties/features from the target phone;
- compare requirements against the Mali reference's documented fallbacks;
- implement and test only the applicable shader/texture fallbacks;
- keep user-generated game shader caches local and out of GitHub.

### Stage E — APK packaging

Script: `tools/android/build_apk.sh`

The script uses Java 17, Android platform 36, build-tools 36.0.0, NDK-provided libc++, `aapt2`, `d8`, `zipalign`, and `apksigner`. Its toolchain assumptions need to be pinned explicitly; the native scripts separately target API 30 and the manifest has min SDK 30 / target SDK 34.

**Important:** the ordinary developer APK layout can contain compiled game code and must remain private. The candidate public shell path is `RELEASE=1` plus `tools/android/make_shell.sh`, which verifies the shell layout. Do not upload a developer APK or any game-derived library/shader as a workflow artifact.

### Stage F — Optional on-device compiler

Script: `tools/android/build_llvm.sh`

This builds LLVM 19.1.5 for Android and is optional/high-cost. The upstream script estimates about 1.5 GB RAM per build job and about 4 GB during linking. Do not enable this in CI until it is proven necessary and runner memory/time are budgeted.

## Vulkan diagnostic and BC decoder validation

A separate diagnostic-only Android app lives in `tools/vulkan-diagnostic/`. It queries device properties, selected Vulkan feature bits, texture-format sampling, and MSAA limits. It does not include game code or request access to game files.

The original diagnostic APK was run on the target Moto G35 5G. The collected report is recorded in [MALI_G57_DEVICE_REPORT.md](MALI_G57_DEVICE_REPORT.md). It confirms Vulkan 1.3.278, buffer device address, descriptor indexing, and shaderInt64; BC compression and clipDistance are unavailable.

The Android BC1-BC5 CPU fallback patch was included in the successful Android ARM64 shell-library compilation in workflow run `48344240931`. Host-side tests in `scripts/test-bc-decoder.py` extract the actual BC decoder functions from the pinned upstream `textures.cpp` and check known output vectors for BC1, BC2, BC3, BC4 (both interpolation modes), and BC5. All eight vectors passed in workflow run `48364942516`.

A second diagnostic build now compiles those same pinned-upstream decoder functions for Android `arm64-v8a` and exposes a **Run BC1–BC5 ARM64 tests** button. Workflow run `48365615597` built and verified the APK and uploaded artifact `Mali-ARM64-BC-Decoder-Diagnostic` (artifact ID `16313947842`, expires 2026-12-16). This verifies ARM64 compilation and packaging, not yet execution on the user's phone.

**Remaining limitation:** even after the on-device vector test passes, end-to-end texture upload, Vulkan sampling, visual quality, and performance on the Mali-G57 remain untested. A rendered texture/readback test is still required.

## Next implementation sequence

1. [x] Build and run the standalone Vulkan diagnostic on the target phone.
2. [x] Record the device report and compare it with the primary renderer source.
3. [x] Audit Plume's Vulkan feature negotiation and the missing clipDistance capability.
4. [x] Prepare the Android BC1-BC5 CPU fallback patch and verify it against the pinned upstream revision.
5. [x] Record direct dependency revisions and observed licenses.
6. [x] Prepare the portable Android environment patch; CI verifies both downstream patches, all three upstream dependency patches, and shell syntax.
7. [x] Run the pinned source-preparation script in a clean Linux workspace and restore the pinned host-side codegen tool (workflow run `48344240931`).
8. [x] Restore the verified Android SDK, configure Android ARM64, and compile the clean shell libraries (workflow run `48344240931`).
9. [x] Add focused output-vector tests for the exact upstream BC1-BC5 decoder functions (workflow run `48364942516`).
10. [x] Build the ARM64 diagnostic APK containing the exact upstream decoder tests (workflow run `48365615597`).
11. [x] Install the diagnostic APK on the Moto G35 and run all eight BC1-BC5 decoder vectors on-device; all eight passed.
12. [x] Add and run the Vulkan BC1-BC5 CPU decode → texture upload → compute sampling/readback tests on the Moto G35; all comparisons passed with zero mismatches.
13. [x] Audit the pinned GTA V production texture host-format policy for Android Mali and add CI regression checks for BC1-BC5 format selection and component swizzles.
14. [ ] Validate the complete production texture-cache upload path and real renderer sampling on the target phone. The pinned `textures.cpp` decoder has been audited: it uses SDK `GetMipLocation`/`GetMipExtent`, swizzle-aware tiled bounds, `GetTiledOffset2D`/`GetTiledOffset3D`, per-row endian conversion, and fetch-component swizzles. CI now guards these call sites with `scripts/test-android-texture-layout.py`; this is a source-regression check only, not proof of correct output for real Xenos fixtures or a device renderer.
15. [ ] Design and test the Mali-specific shader pipeline before shader preparation.
16. [ ] Package only the clean public shell after verifying its contents.

## Explicit non-goals

- No disc images, title updates, extracted assets, generated game code, game libraries, game shaders, save data, memory dumps, or shader caches in this repository.
- No public artifact containing game-derived output.
- No claim that Mali-G57 MC4 is supported until the app is tested on the actual device.


## Production Xenos texture-layout audit (2026-12-15)

The pinned upstream `gtav/src/native/textures.cpp` was reviewed at `2a76184f563e4b604a88bea8eeed1334e77f3220`. The production decode path already performs the major layout operations before Vulkan upload:

- Uses `TextureInfo::GetMipLocation` and `GetMipExtent`, including packed small base mips.
- Uses `GetTiledAddressUpperBound2D` to bound tiled source ranges and `GetTiledOffset2D` to untile rows in contiguous block runs.
- Uses `GetTiledOffset3D` for volume texture blocks.
- Applies Xenos endian conversion to each row before format conversion/upload.
- Applies fetch-constant component swizzles after mapping guest components to host components.
- Bounds guest memory reads and aligns each decoded mip payload to 16 bytes.

Added `scripts/test-android-texture-layout.py`, run against that exact pinned source in the upstream patch-check workflow. It guards these production helper call sites against accidental removal. It deliberately does not claim to validate the SDK helper mathematics, golden Xenos tiled/mip byte layouts, the downstream Plume image-copy path, or real-game visual output. Those require deterministic synthetic Xenos layout fixtures and ultimately an end-to-end device renderer test.


## Synthetic Xenos tiled-address fixtures (2026-12-15)

Added `scripts/test-xenos-tiled-addresses.py`, using the 2D and 3D tiled-address equations from the pinned ReXGlue SDK `util.cpp` at `f5337cdc947ff6d4c4196737e2c807a48f2a1fc2`.

The fixture checks:
- Known 2D byte-offset anchors for 4-byte blocks.
- No address aliases among all 32x32 blocks in a 2D tile for 1, 2, 4, 8 and 16 bytes per block.
- Coverage by the SDK's 2D tile upper-bound rule.
- No aliases among all 32x32x4 blocks in a 3D tile for 1, 2, 4 and 8 bytes per block, and containment in the expected tile span.
- Monotonic 2D macro-tile origin ordering.

These are equation-level synthetic/property tests. They do not yet exercise the compiled SDK implementation, packed mip-tail placement, endian transformations, guest swizzles, or real captured Xenos texture bytes. The workflow runs both these fixtures and static guards against the exact pinned production decoder.


## Synthetic Xenos packed-mip, endian and swizzle fixtures (2026-12-15)

Added `scripts/test-xenos-mip-endian-swizzle.py`, based on the pinned ReXGlue SDK `info.cpp` / `info.h` at `f5337cdc947ff6d4c4196737e2c807a48f2a1fc2` and the pinned GTA V production `textures.cpp` at `2a76184f563e4b604a88bea8eeed1334e77f3220`. CI now runs fixed expected-value fixtures for:

- Packed mip-tail offsets for square 32x32, wide 64x16 and tall 16x64 layouts, including BC block-coordinate conversion and the non-packed threshold.
- Xenos endian modes `8in16`, `8in32`, and `16in32`, plus unchanged bytes for no-swap and incomplete trailing groups.
- Fetch-component swizzles for RGBA, single-channel, two-channel and RGB565 host mappings, including constant ZERO/ONE selectors.

These tests are deterministic helper-level fixtures, not real captured Xbox texture payloads. They do not yet validate the complete `TextureInfo::Prepare` memory sizing against hardware captures, all texture formats/dimensions, the downstream Plume image-copy path, or visual output from the game renderer on the Moto G35. The existing tiled-address and production source guards remain enabled.


## Pinned Plume Vulkan texture-upload contract (Stage 11, 2026-12-15)

Added `scripts/test-plume-vulkan-texture-upload.py` and integrated it into `Android Upstream Patch Check`. It reads the exact Plume checkout already pinned by the workflow (`renderbag/plume`, commit `0ce184b19270e49236afbb74052a6b267494b86b`) and checks:

- Vulkan texture creation includes transfer-destination and sampled usage, and retains declared mip and array-layer counts.
- Placed-footprint staging uploads preserve the buffer offset, destination mip/layer, footprint dimensions and row/image pitch fields, then issue `vkCmdCopyBufferToImage`.
- The backend exposes image-layout barriers around transfer use.
- The Plume interface represents staging footprint offset/row width and mip/layer subresources.
- Independent row-footprint examples cover decoded RGBA8, R8 and RG8 fallback output, plus native BC1/BC3 reference layouts.

Scope: this is a pinned-source contract guard and arithmetic fixture, not an executed Vulkan upload. It does not submit commands to the Mali-G57, inspect actual staging-buffer contents, validate all VkFormat feature support, test synchronization on-device, or prove a game texture appears correctly. Next required evidence is an Android Vulkan integration probe that uploads a known synthetic image through the same Plume copy path and reads it back for byte/pixel comparison.


## Android Vulkan placed-footprint upload/readback probe (Stage 12, 2026-12-15)

Extended `tools/vulkan-diagnostic/app/src/main/cpp/vulkan_texture_probe.cpp` and the diagnostic UI. The device-side test now creates an optimal RGBA8 image with a base extent of 8x8, two mip levels and two array layers. It uploads a synthetic 4x4 pattern into mip level 1 / array layer 1 using a staging footprint with a nonzero source offset (16 bytes), a padded row length (6 texels for a 4-texel image row), and a 4-row image height. It then copies that selected subresource back into a separate nonzero staging offset (128 bytes), preserving the padded row pitch, and compares all 64 meaningful pixel bytes.

This directly exercises Vulkan's `VkBufferImageCopy` fields corresponding to Plume's placed-footprint upload semantics: buffer offset, row length, image height, mip level, array layer and image extent. It also exercises image layout transitions and a real queue submission on the Android GPU. It is still a focused Vulkan API probe, not a call through Plume's C++ `VulkanCommandList::copyTextureRegion` implementation; it does not establish complete renderer integration or game rendering.

The GitHub workflow `.github/workflows/mali-vulkan-diagnostic.yml` now labels the ARM64 diagnostic APK as Stage 12. Install the new APK on the Moto G35, run **Run Vulkan footprint upload/readback test**, then copy and share the diagnostic report. The report must show `VULKAN RGBA FOOTPRINT UPLOAD/READBACK PASSED` with zero mismatches before this device-side gate is considered passed.


## Mali-G57 device-side Vulkan and texture validation (Stage 13, 2026-12-15)

The user ran the diagnostic APK on the Moto G35 5G (Mali-G57, Vulkan 1.3.278). Across the submitted diagnostic reports, all five device-side gates passed:

- **BC1-BC5 decoder vectors:** all eight vectors passed using the pinned production decoder functions compiled for ARM64.
- **Vulkan placed-footprint upload/readback:** synthetic 4x4 RGBA8 payload, mip level 1, array layer 1, nonzero staging offsets and padded row pitch; 64 bytes compared, zero mismatches.
- **Vulkan compute shader sampling:** synthetic 8x8 RGBA8 image sampled with texelFetch; 256 channel comparisons, zero mismatches.
- **BC1-BC5 CPU decode → GPU sampling:** synthetic BC1, BC2, BC3, BC4 and BC5 blocks decoded on CPU, uploaded as RGBA8 and sampled by compute shader; 320 channel comparisons, zero mismatches.
- **BC4/BC5 production host-format sampling:** BC4 uploaded as R8_UNORM and BC5 as R8G8_UNORM; both formats reported sampled and transfer-destination support; 64 channel comparisons, zero mismatches.

The Mali-G57 reports textureCompressionBC = NO and native BC1/BC3/BC7 sampling unavailable. The validated fallback policy remains BC1/BC2/BC3 → RGBA8, BC4 → R8_UNORM, and BC5 → R8G8_UNORM. The successful tests establish that the decoder, Vulkan upload/readback, compute sampling, and selected fallback host formats work for the synthetic test vectors on this device.

**Scope boundary:** these tests do not yet execute the complete GTA V production texture-cache path through Plume, validate real captured Xenos texture payloads, compile/load the generated GTA V game library, or demonstrate game rendering or playability. Do not describe the game as running.

## Next implementation sequence after Stage 13

1. [x] Run the ARM64 BC1-BC5 production decoder vectors on the Moto G35.
2. [x] Run the Vulkan footprint upload/readback probe on the Moto G35.
3. [x] Run the Vulkan compute shader texture-sampling probe on the Moto G35.
4. [x] Run the BC1-BC5 CPU-decode → Vulkan GPU-sampling probe on the Moto G35.
5. [x] Run BC4 R8_UNORM / BC5 R8G8_UNORM GPU-sampling probe on the Moto G35.
6. [ ] Build a focused integration test around the actual pinned Plume Vulkan texture-copy implementation, preserving the synthetic-data-only boundary.
7. [ ] Add deterministic synthetic Xenos texture fixtures that pass through the production decode/layout helpers and compare known host pixels.
8. [ ] Only after those integration gates, build and test the complete renderer/runtime path; separately validate shader compatibility and performance on the target phone.


## Pinned Plume Vulkan copy mapping fixtures (Stage 14, 2026-12-15)

Added `scripts/test-plume-vulkan-copy-fixtures.py` and the dedicated workflow `.github/workflows/plume-vulkan-copy-fixtures.yml`. CI checks out the exact Plume revision `0ce184b19270e49236afbb74052a6b267494b86b`, verifies the production `VulkanCommandList::copyTextureRegion` upload and readback branches, and runs deterministic field-mapping/footprint arithmetic fixtures.

The source-derived checks cover:
- Upload staging offset, row length and image height rounding, destination mip and array layer, destination XYZ offset, extent, and `vkCmdCopyBufferToImage`.
- Readback row/image byte pitches, block-coordinate byte offset, source mip/layer, optional source box offsets/extents, and `vkCmdCopyImageToBuffer`.
- RGBA8, R8, RG8, BC1 and BC3 footprint examples, including odd dimensions and nonzero subresource/offset cases.

Workflow run [49614130969](https://github.com/Toxicxs/LS-Recomp-Mali-Edition/actions/runs/49614130969) completed successfully. This is stronger source-derived regression coverage for the exact pinned Plume implementation, but it does **not** compile or execute Plume's C++ backend and does not submit commands to the Mali GPU. The existing Android footprint test remains a direct Vulkan API probe, not a Plume runtime test.

## Next integration gate

1. [x] Add source-derived tests for the exact pinned Plume upload/readback field mapping and row-pitch arithmetic.
2. [ ] Build a small Android integration target that links the pinned Plume Vulkan backend and exercises its public texture-copy API with synthetic data on the Moto G35. Keep all game files and game-derived data out of the test.
3. [ ] Compare Plume-path readback bytes against deterministic expected RGBA8/R8/RG8 patterns, including mip/layer and padded-footprint cases.
4. [ ] Only after the Plume integration passes, proceed to real production texture-cache integration and renderer startup testing.


## Stage 15 — pinned Plume Android backend runtime smoke test (2026-12-15)

Added a diagnostic entry point that compiles the exact pinned Plume Vulkan backend (renderbag/plume, commit 0ce184b19270e49236afbb74052a6b267494b86b) and invokes its real VulkanInterface on Android. The on-device test will:

- Initialize Plume's Vulkan instance and enumerate devices.
- Ask Plume to create its logical Vulkan device using the backend's own extension/feature negotiation.
- Create a Plume COPY queue, command list, and fence; submit an empty command list and wait for completion.

The diagnostic workflow checks out Plume and its declared submodules at the pinned revision, then compiles the backend into the ARM64 APK. This is the first direct build/runtime integration gate for Plume rather than a source-derived contract check. A successful build does not mean the phone test passed: the user must run the new in-app test and share its report.

Scope limitation: this smoke test does not yet allocate/copy/read back a texture through Plume, exercise the GTA V production texture cache, initialize the game renderer, or prove game compatibility. Those remain subsequent gates. No game files are accessed or packaged.
