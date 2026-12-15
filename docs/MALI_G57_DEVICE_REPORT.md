# Mali-G57 Vulkan device report

Report collected from the user's Moto G35 5G using the repository's standalone diagnostic APK.

- Diagnostic report version: 2
- Physical devices: 1
- GPU: Mali-G57 (integrated)
- Vendor ID: `0x13b5`
- Device ID: `0x90910010`
- Vulkan API: `1.3.278`
- Driver version: `205524992` (raw Vulkan value; do not infer a marketing version)
- Maximum 2D image dimension: 16384
- Uniform/storage buffer range: 2147483648 bytes each

## Reported feature matrix

| Capability | Device result |
|---|---|
| bufferDeviceAddress | Yes |
| descriptorIndexing | Yes |
| shaderInt64 | Yes |
| textureCompressionBC | No |
| textureCompressionASTC_LDR | Yes |
| textureCompressionETC2 | Yes |
| clipDistance | **No** |
| vertexPipelineStoresAndAtomics | **No** |
| Color sample counts | 1x, 4x, 8x |
| Depth sample counts | 1x, 4x, 8x |
| BC1 / BC3 / BC7 sampled formats | No |
| ASTC 4x4 sampled format | Yes |
| R8 / R8G8 / RGBA8 sampled + linear + transfer-dst | Yes |
| R16_UNORM sampled + linear + transfer-dst | Yes |
| R16G16_UNORM and R16G16B16A16_UNORM sampled + transfer-dst | Yes; linear filtering unavailable |
| R16G16B16A16_SNORM sampled + transfer-dst | Yes; linear filtering unavailable |
| R16/RG16/RGBA16_SFLOAT sampled + linear + transfer-dst | Yes |
| R32/RG32/RGBA32_SFLOAT sampled + linear + transfer-dst | Yes |
| `VK_KHR_buffer_device_address` | Present |
| `VK_EXT_descriptor_indexing` | Present |
| `VK_KHR_shader_float16_int8` | Present |
| `VK_KHR_16bit_storage` | Present |
| Total device extensions | 121 |

## Engineering implications

1. **Vertex pipeline stores and atomics are absent.** This is a known compatibility case in upstream GTA V Recomp history, but the fix is newer than the Android v0.5.0 source pin. Upstream commit `c95edec87680ba1062ff796c27bc27eed57ff0cf` (Dec 5, 2026; “Android: Mali GPUs without vertexPipelineStoresAndAtomics start”) changes the REX Vulkan SDK so the feature is not mandatory on Android. Its documented limitation is that emulated-GPU vertex-shader memory exports are not emulated; those individual draws fail. The GTA V native renderer does not use this feature. This provides a plausible device-initialization path, not proof that every game workload works.
2. **Important version gap:** comparing upstream `c95edec` with the Android release pin `51d0fea` shows the pin is 61 commits behind the Mali compatibility fix. Do not assume Android v0.5.0 already contains it. The migration must selectively backport the SDK feature-gate change and its command-processor behavior, then compile and test. Do not wholesale replace the release source with a newer upstream revision.
3. **clipDistance is absent.** The report alone does not establish a blocker. Audit the pinned native renderer's pipeline state and generated SPIR-V for clip-distance use; if required, add a narrowly scoped shader/pipeline fallback and validate it. Do not conflate this with `vertexPipelineStoresAndAtomics`.
4. **BC compression is unavailable:** Android must use the CPU BC1-BC5 decode path and uncompressed host formats. The measured host formats R8, R8G8 and RGBA8 support sampled images, linear filtering and transfer destination, matching the planned BC4/BC5/BC1-BC3 fallbacks.
5. **16-bit normalized formats:** R16G16_UNORM and RGBA16_UNORM are sampleable and transfer destinations, but do not support linear filtering. RGBA16_SNORM has the same lack of linear filtering. The renderer must use nearest sampling or a tested alternate format where linear filtering is required.
6. **ASTC is not a drop-in replacement for BC:** existing BC blocks cannot simply be labelled ASTC. Keep the CPU decode path.
7. **MSAA:** 4x and 8x are reported for both color and depth, but actual per-format render-target support and memory/performance still need validation.
8. **Shader pipeline:** the pinned Android SPIR-V script contains Adreno-specific workarounds. Do not apply those unchanged to Mali.

## Next actions

- Backport the narrowly scoped REX Vulkan feature gate from upstream `c95edec` to the SDK patch used by the exact Android v0.5.0 pin; verify that unsupported vertex-shader memory exports are explicitly diagnosed/skipped.
- Audit clip-distance use in the pinned native renderer and shaders.
- Run the on-device BC decoder, Vulkan texture upload/readback, shader-sampling and Plume tests; the report's “not run yet” fields mean those checks are not evidence from this diagnostic session.
- Keep the Android Clang job count at one on this 4 GB device profile and measure actual peak memory.
- Only then attempt staged Android native builds.

## Validation boundary

This is a capability report from one physical phone. It is not proof of game compatibility, stable performance, thermal behavior, successful code generation/linking, or a working game build. The diagnostic app accessed no game data.
