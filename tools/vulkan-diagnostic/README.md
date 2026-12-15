# Mali Vulkan Stage 8 — Renderer Format Capability Diagnostic

A small Android ARM64 app that reports Vulkan device properties and runs eight known-output vectors through the exact BC1-BC5 decoder functions from the pinned upstream `textures.cpp`. It does not load game files, game assets, or any game runtime.

## Build

The GitHub Actions workflow `.github/workflows/mali-vulkan-diagnostic.yml` builds the ARM64 debug APK on manual dispatch or when the diagnostic files or generator change.

The workflow checks out the pinned upstream decoder source at commit `2a76184f563e4b604a88bea8eeed1334e77f3220`, generates the JNI test source from those exact functions, then builds and verifies the APK for `arm64-v8a`.

The workflow installs:
- JDK 17
- Android SDK platform 35 and build-tools 35.0.0
- Android NDK 27.2.12479018
- CMake 3.22.1
- Gradle 8.9

## Install and run on the target phone

1. Open the repository's **Actions** tab.
2. Select **Mali Vulkan Stage 8 - Renderer Format Capabilities** and open the successful run.
3. Download the `Mali-ARM64-Stage8-Renderer-Format-Test` artifact and extract the APK.
4. Install the APK on the target Android phone and open **Mali Vulkan + BC Decoder Diagnostic**.
5. Tap **Run BC1–BC5 ARM64 tests**. Wait for the result to appear.
6. Tap **Copy diagnostic report** and paste the complete report into the project discussion.

The BC button should show `ALL 8 BC1-BC5 VECTORS PASSED` if all checks succeed. If any check fails, the output identifies the vector and byte offset. Please share the entire copied report either way.

If Android blocks installation, allow installation from the browser/file manager used to open the APK, then disable that permission again afterward.

## Stage 6: CPU decoder to Vulkan GPU sampling

The Stage 6 APK includes an end-to-end synthetic texture test that uses the exact BC decoder functions generated from the pinned upstream `textures.cpp`:

1. Decode one synthetic 4x4 block for each of BC1, BC2, BC3, BC4 and BC5 on the ARM64 CPU.
2. Expand BC4 to grayscale RGBA8 and BC5 to RGBA8 (R/G channels, opaque alpha), because this Mali device does not expose BC texture compression.
3. Upload the resulting 20x4 RGBA8 image to an optimal-tiled Vulkan image.
4. Sample the image with a Vulkan compute shader using `texelFetch`.
5. Read the shader output back to the CPU and compare every channel against the decoder output.

In the app, run **Run BC1–BC5 CPU decode → Vulkan GPU test**. A pass is reported as
`BC1-BC5 CPU DECODE -> VULKAN GPU SAMPLING PASSED`. Also run the separate
**BC4 R8 / BC5 RG8 GPU sampling test** to test the single/two-channel fallback formats.

This validates synthetic texture upload and GPU sampling, not GTA V's full renderer, its production shaders, frame presentation, visual quality, or game performance. Share the complete copied diagnostic report, including any Vulkan error code, even if a test fails.

## Stage 7: production texture host-format policy

The pinned GTA V renderer source `gtav/src/native/textures.cpp` has been audited against the target Mali-G57 capabilities and the on-device Stage 6 results. Its Android BC fallback policy is:

| Guest format | CPU conversion | Host texture format |
|---|---|---|
| DXT1 / BC1 | BC1 decode | RGBA8 UNORM |
| DXT2/3 / BC2 | BC2 decode | RGBA8 UNORM |
| DXT4/5 / BC3 | BC3 decode | RGBA8 UNORM |
| DXT5A / BC4 | BC4 decode | R8 UNORM |
| DXN / BC5 | BC5 decode | R8G8 UNORM |

The renderer's component mapping also matters: BC4 is a single-channel guest texture, while BC5 exposes R/G and replicates G into the remaining host components. Android deliberately skips the opaque-BC1-to-B5G6R5 optimization until that host format is independently verified.

The new CI regression script `scripts/test-android-texture-policy.py` checks these exact policy decisions against the pinned upstream source after applying the downstream Android patch. This is a source-policy regression check, not a runtime test of the full texture cache or render pipeline. Stage 6 separately verified Vulkan upload and shader sampling on the phone for the synthetic fallback formats.

## Decoder vectors covered

- BC1 opaque color and punch-through transparency
- BC2 explicit alpha
- BC3 alpha endpoint
- BC4 eight-step interpolation and the six-step special values (0 and 255)
- BC5 two-channel output

The vector test exercises the CPU decoder functions on the phone's ARM64 CPU. It does **not** yet test Vulkan texture upload, GPU sampling, full renderer integration, visual quality, or performance.

## Stage 8: production renderer format capabilities

The report now queries the Vulkan optimal-tiling feature flags for host formats referenced by the pinned GTA V texture decoder. For each format it reports `sampled`, `linear`, and `transfer-dst` independently. The list includes R8/RG8/RGBA8, R16/RG16/RGBA16 UNORM, RGBA16 SNORM, half-float R/RG/RGBA, and 32-bit float R/RG/RGBA.

Pay particular attention to `R16G16B16A16_UNORM` versus `R16G16B16A16_SNORM`. The upstream Android code contains an Adreno-specific UNORM-to-SNORM workaround; this report determines whether the Mali device exposes the required UNORM sampled-image capability, but it does not yet change that upstream behavior. A format is a candidate for the production upload path only when its required sampled and transfer-destination bits are present; linear filtering is reported separately.

After installing the new APK, tap **Copy diagnostic report** and send the complete report. This remains a capability query, not a test of real texture-cache uploads, mip chains, tiled guest-memory decoding, or game rendering.

## Vulkan report fields

- GPU name, vendor/device IDs, Vulkan API and driver version
- Buffer device address and descriptor indexing
- 64-bit shader integers and clip-distance support
- BC, ASTC and ETC2 texture-compression feature bits
- BC1/BC3/BC7/ASTC 4x4 sampled-format availability
- Color/depth MSAA sample counts
- Selected Vulkan device extensions

A successful diagnostic report does not prove that the game renderer works. It is only a capability and decoder-correctness check to guide the next engineering step.


## Stage 17 — Plume odd-size and mip-chain texture transfer

The Plume Android runtime probe now exercises the pinned backend's real texture-copy API with synthetic RGBA8 data across four cases: 1x1, 7x5, 13x9, and a 16x8 texture with five mip levels. Each mip is uploaded through a Plume placed footprint, copied back through Plume, and compared byte-for-byte. Staging offsets are 16-byte aligned and each mip uses its own dimensions and row width.

This is an on-device test once the APK is installed and run. A successful GitHub Actions build only proves compilation and packaging. The phone report must show all four cases passing with zero mismatches. It still does not test Plume BC-compressed texture formats, GTA V's production texture cache, real Xenos captures, shaders, or game rendering.


## Report version 2 — renderer feature gate

The report now includes the core Vulkan feature `vertexPipelineStoresAndAtomics`. This is important because the Android renderer may conditionally enable GPU paths that require vertex-stage storage-buffer writes and atomics. A device reporting `NO` must not be treated as proof that all rendering is impossible; it means the renderer must use a supported fallback or disable only the dependent path.

The v2 diagnostic APK was built by workflow run `49647437587` on branch `migration/upstream-v0.5.0-android-build`. Download the artifact named `Mali-ARM64-Stage17-Plume-Mip-Texture-Test` from that run, install its APK, open the app, tap **Copy diagnostic report**, and share the complete text. The report header should say `Report version: 2` and include `vertexPipelineStoresAndAtomics: YES/NO` for each physical device.

The successful workflow confirms that the APK compiled and was packaged for ARM64. It does not establish the feature value on the Moto G35; that value is known only after running the APK on the phone.


## Stage 17 diagnostic refinement — pitch, offsets and row guards

The Plume runtime probe has been expanded after the Moto G35 reported 139 mismatches on a 7x5 RGBA8 round trip. The new probe deliberately tests:

- 1x1 tightly packed control case.
- 7x5 with tight 28-byte rows.
- 7x5 with padded 32-byte rows (8 texels per row).
- 13x9 with padded rows (16 texels per row).
- 16x8 across five mip levels with padded rows.
- Separate non-zero, 64-byte-aligned upload and readback offsets.
- Per-pixel patterns, per-row mismatch counts, and first actual/expected byte diagnostics.

The test compares only active pixel bytes; row padding is reserved to reveal pitch handling and is not treated as image content. It continues to later cases after a failure. This is a diagnostic refinement, not a fix to Plume. The result on the phone will tell us whether the failure follows tight pitch, padded pitch, offsets, or mip-level handling. No production renderer patch should be made until the report isolates the cause.

To run the revised probe, build/install the latest Mali Vulkan Stage 17 APK from the migration branch workflow, then run the Plume Vulkan backend runtime test and share the complete report.
