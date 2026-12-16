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

Stage 22 validates the tested Plume staging/copy and decoded-BC paths; it does **not** validate native compressed BC Plume formats, the GTA V texture cache, or full game rendering. The Stage 17/18 failures are retained as historical diagnostics, not current open failures for the Stage 22 fixtures.

## Engineering implications

1. **Positive baseline:** the device reports Vulkan 1.3 and the queried buffer-device-address, descriptor-indexing, and shaderInt64 capabilities. This is encouraging, but does not prove the complete renderer or its dependency layer initializes correctly.
2. **BC compression is unavailable:** the primary source's `gtav/src/native/textures.cpp` already contains CPU decoders for BC1 through BC5, but selects them only on iOS (`TARGET_OS_IPHONE`). Non-iOS builds currently select native BC formats. Android therefore needs a deliberate, tested fallback before textures using those formats can be relied on. This is a candidate adaptation, not yet implemented.
3. **ASTC is not a drop-in replacement for BC:** the existing BC bitstream cannot simply be labelled ASTC. The current CPU decode path converts BC blocks to uncompressed host formats; evaluate and test that path on Android before considering another strategy.
4. **Clip distance is unavailable:** the pinned ReXGlue v0.10.0 pipeline already checks `shaderClipDistance` at runtime. If absent but `shaderCullDistance` is present, it uses the cull-distance path; if neither is present, it suppresses user clip planes rather than emitting unsupported `ClipDistance` SPIR-V. This is a compatibility fallback with possible visual consequences for guest user-clip-plane effects, not proof of identical rendering. The original diagnostic did not report `shaderCullDistance`, so that capability still needs to be collected.
5. **MSAA:** 4x and 8x are reported for both color and depth. Actual render-target format support and memory/performance still need validation.
6. **Shader pipeline:** the pinned upstream Android SPIR-V script contains Adreno-specific workarounds. Do not run it unchanged as a Mali pipeline. The presence of shaderInt64 on this phone also does not make those Adreno workarounds appropriate.

## Next actions

- Extend the device diagnostic to report `shaderCullDistance` separately from `shaderClipDistance` and validate user-clip-plane behavior on the phone.
- Keep the tested BC1-BC5 CPU-to-RGBA8 fallback; native compressed BC formats remain unsupported and untested.
- Inventory and pin the SDK/codegen dependencies and make the Android toolchain reproducible.
- Only then attempt staged Android native builds. No game-specific data or generated outputs belong in this repository or public CI artifacts.

## Validation boundary

This is a capability report from one physical phone. It is not proof of game compatibility, stable performance, thermal behavior, or a working game build. No game files were accessed by the diagnostic app.
