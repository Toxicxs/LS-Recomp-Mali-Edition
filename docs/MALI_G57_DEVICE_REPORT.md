# Mali-G57 Vulkan device report

Report collected from the user's Moto G35 5G using the repository's standalone diagnostic APK.

- Diagnostic report version: 1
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
| clipDistance | No |
| vertexPipelineStoresAndAtomics | Pending new diagnostic run |
| Color sample counts | 1x, 4x, 8x |
| Depth sample counts | 1x, 4x, 8x |
| BC1 / BC3 / BC7 sampled formats | No |
| ASTC 4x4 sampled format | Yes |
| `VK_KHR_buffer_device_address` | Present |
| `VK_EXT_descriptor_indexing` | Present |
| `VK_KHR_shader_float16_int8` | Present |
| `VK_KHR_16bit_storage` | Present |
| Total device extensions | 121 |

## Engineering implications

The diagnostic report has been upgraded to version 2 and now queries `vertexPipelineStoresAndAtomics` directly from `VkPhysicalDeviceFeatures`. The previous device report did not include this field, so its value must not be assumed. Await the rebuilt APK and a fresh report from the Moto G35 before deciding whether the renderer feature gate needs the upstream compatibility path.

1. **Positive baseline:** the device reports Vulkan 1.3 and the queried buffer-device-address, descriptor-indexing, and shaderInt64 capabilities. This is encouraging, but does not prove the complete renderer or its dependency layer initializes correctly.
2. **BC compression is unavailable:** the primary source's `gtav/src/native/textures.cpp` already contains CPU decoders for BC1 through BC5, but selects them only on iOS (`TARGET_OS_IPHONE`). Non-iOS builds currently select native BC formats. Android therefore needs a deliberate, tested fallback before textures using those formats can be relied on. This is a candidate adaptation, not yet implemented.
3. **ASTC is not a drop-in replacement for BC:** the existing BC bitstream cannot simply be labelled ASTC. The current CPU decode path converts BC blocks to uncompressed host formats; evaluate and test that path on Android before considering another strategy.
4. **Clip distance is unavailable:** the report alone does not establish a blocker. Audit the primary renderer's shaders and Vulkan pipeline state to determine whether it requires the feature or can avoid it.
5. **MSAA:** 4x and 8x are reported for both color and depth. Actual render-target format support and memory/performance still need validation.
6. **Shader pipeline:** the pinned upstream Android SPIR-V script contains Adreno-specific workarounds. Do not run it unchanged as a Mali pipeline. The presence of shaderInt64 on this phone also does not make those Adreno workarounds appropriate.

## Next actions

- Audit renderer/pipeline use of clip distance and all Vulkan features queried by the diagnostic.
- Review the existing BC1-BC5 CPU decoder and make Android format selection capability-safe; add tests or a focused validation before enabling it.
- Inventory and pin the SDK/codegen dependencies and make the Android toolchain reproducible.
- Only then attempt staged Android native builds. No game-specific data or generated outputs belong in this repository or public CI artifacts.

## Validation boundary

This is a capability report from one physical phone. It is not proof of game compatibility, stable performance, thermal behavior, or a working game build. No game files were accessed by the diagnostic app.
