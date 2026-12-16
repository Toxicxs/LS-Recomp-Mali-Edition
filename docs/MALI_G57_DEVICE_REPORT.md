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
| vertexPipelineStoresAndAtomics | No |
| textureCompressionBC | No |
| textureCompressionASTC_LDR | Yes |
| textureCompressionETC2 | Yes |
| clipDistance | No |
| Color sample counts | 1x, 4x, 8x |
| Depth sample counts | 1x, 4x, 8x |
| BC1 / BC3 / BC7 sampled formats | No |
| ASTC 4x4 sampled format | Yes |
| `VK_KHR_buffer_device_address` | Present |
| `VK_EXT_descriptor_indexing` | Present |
| `VK_KHR_shader_float16_int8` | Present |
| `VK_KHR_16bit_storage` | Present |
| Total device extensions | 121 |

## Plume transfer history

The earlier on-device reports showed real intermediate failures:

- **Stage 17:** 3/5 cases passed. The 13×9 texture at pitch 64 had 76 mismatches; the 16×8 five-level mip chain had 287.
- **Stage 18:** 4/9 cases passed. Failures remained for 7×5 padded pitch 32, 13×9 pitches 52/56/60, and the mip chain (4 mismatches). Pitch 64 and shifted-offset pitch 64 passed.
- **Stage 22:** the later integrated diagnostic superseded those failures for its tested paths: 1×1, 7×5, 13×9, and the 16×8 five-mip chain passed with 0 mismatches across 8 subresources and 1,304 meaningful bytes. BC1–BC5 CPU-decoded RGBA8 transfer also passed (320 bytes, 0 mismatches).

Stage 22 validates the tested Plume staging/copy and decoded-BC paths; it does **not** validate native compressed BC Plume formats, the GTA V texture cache, or full game rendering. Stage 17/18 failures are historical for the tested fixtures, not current open failures.

## Engineering implications

1. **Positive baseline:** the device reports Vulkan 1.3 and the queried buffer-device-address, descriptor-indexing, and shaderInt64 capabilities. This is encouraging, but does not prove the complete renderer or its dependency layer initializes correctly.
2. **BC compression is unavailable:** the Moto G35 reports `textureCompressionBC = NO`. The downstream Android patch enables the existing BC1–BC5 CPU decoder path and converts decoded blocks to host formats; Stage 22 passed its decoded-BC upload/readback fixtures. Native compressed BC Plume formats and the GTA V texture-cache integration remain unvalidated.
3. **ASTC is not a drop-in replacement for BC:** the existing BC bitstream cannot simply be labelled ASTC. The current CPU decode path converts BC blocks to uncompressed host formats; evaluate and test that path on Android before considering another strategy.
4. **Clip distance is unavailable:** the pinned ReXGlue pipeline uses `shaderCullDistance` when `shaderClipDistance` is absent and cull distance is supported; if neither is available, it suppresses guest user clip planes rather than emitting unsupported SPIR-V. This can affect clipping visuals. The phone report only said `clipDistance = NO`; collect `shaderCullDistance` separately.
5. **Vertex pipeline stores/atomics are unavailable:** the device reports `vertexPipelineStoresAndAtomics = NO`. The Android fallback allows Vulkan device and command-processor initialization without falsifying the feature bit. However, the pinned draw path still rejects vertex-shader memory-export draws. The SPIR-V translator contains compute-shader generation scaffolding, but the pinned primitive scheduler does not select that mode and the Vulkan command processor has no compute dispatch for it. Removing the per-draw guard now would silently lose required writes or break draws, so the limitation remains open pending a complete compute/raster integration and device tests.
6. **MSAA:** 4x and 8x are reported for both color and depth. Actual render-target format support and memory/performance still need validation.
7. **Shader pipeline:** the pinned upstream Android SPIR-V script contains Adreno-specific workarounds. Do not run it unchanged as a Mali pipeline. The presence of shaderInt64 on this phone also does not make those Adreno workarounds appropriate.

## Next actions

- Extend the device diagnostic to report `shaderCullDistance` separately from `shaderClipDistance`.
- Validate native compressed BC Plume formats and the GTA V texture-cache integration.
- Exercise the missing-feature path on the Moto G35 and record which guest draws require vertex-shader memory exports.
- Keep game-derived inputs and outputs on the user's device; do not commit or upload them.

## Validation boundary

This is a capability report from one physical phone. It is not proof of game compatibility, stable performance, thermal behavior, or a working game build. No game files were accessed by the diagnostic app.
