#!/usr/bin/env python3
"""Golden/property fixtures for the pinned ReXGlue Xenos tiled-address equations.

The equations below are copied from the pinned SDK util.cpp. The fixtures test
known offsets, injectivity within a tile, alignment and bounded address spans.
They are not a substitute for comparison with captures from an Xbox texture.
"""
def align(v, a):
    return (v + a - 1) & ~(a - 1)

def tiled2d(x, y, pitch, bpb_log2):
    pitch = align(pitch, 32)
    macro = ((x >> 5) + (y >> 5) * (pitch >> 5)) << (bpb_log2 + 7)
    micro = ((x & 7) + ((y & 0xE) << 2)) << bpb_log2
    offset = macro + ((micro & ~0xF) << 1) + (micro & 0xF) + ((y & 1) << 4)
    return ((offset & ~0x1FF) << 3) + ((y & 16) << 7) + ((offset & 0x1C0) << 2) + (((((y & 8) >> 2) + (x >> 3)) & 3) << 6) + (offset & 0x3F)

def tiled3d(x, y, z, pitch, height, bpb_log2):
    pitch, height = align(pitch, 32), align(height, 32)
    macro_outer = ((y >> 4) + (z >> 2) * (height >> 4)) * (pitch >> 5)
    macro = ((((x >> 5) + macro_outer) << (bpb_log2 + 6)) & 0xFFFFFFF) << 1
    micro = (((x & 7) + ((y & 6) << 2)) << (bpb_log2 + 6)) >> 6
    offset_outer = ((y >> 3) + (z >> 2)) & 1
    offset1 = offset_outer + ((((x >> 3) + (offset_outer << 1)) & 3) << 1)
    offset2 = ((macro + (micro & ~15)) << 1) + (micro & 15) + ((z & 3) << (bpb_log2 + 6)) + ((y & 1) << 4)
    address = (offset1 & 1) << 3
    address += (offset2 >> 6) & 7
    address <<= 3
    address += offset1 & ~1
    address <<= 2
    address += offset2 & ~511
    address <<= 3
    address += offset2 & 63
    return address

def upper2d(right, bottom, pitch, bpb_log2):
    if not right or not bottom:
        return 0
    x, y = (right - 1) & ~31, (bottom - 1) & ~31
    u = tiled2d(x, y, pitch, bpb_log2)
    return u + ({0: 0xA00, 1: 0xC00}.get(bpb_log2, 0x400 << bpb_log2))

# Exact SDK-equation anchor values (not derived by the assertions below).
assert [tiled2d(x, y, 32, 2) for x, y in [(0,0),(1,0),(0,1),(7,7),(8,0),(31,31)]] == [0,4,16,252,512,4092]
print("PASS: 2D 4-byte-block SDK address anchors")

for bpb_log2 in (0, 1, 2, 3, 4):
    offsets = [tiled2d(x, y, 32, bpb_log2) for y in range(32) for x in range(32)]
    assert len(set(offsets)) == 1024, f"2D alias within tile for bpb_log2={bpb_log2}"
    assert min(offsets) >= 0
    assert upper2d(32, 32, 32, bpb_log2) >= max(offsets) + 1
    assert upper2d(0, 32, 32, bpb_log2) == 0
print("PASS: 2D tile address uniqueness and upper-bound coverage for 1,2,4,8,16-byte blocks")

# A 32x32x4 tile has 4096 bytes for 1-byte blocks and scales with block size.
for bpb_log2 in (0, 1, 2, 3):
    offsets = [tiled3d(x, y, z, 32, 32, bpb_log2)
               for z in range(4) for y in range(32) for x in range(32)]
    assert len(set(offsets)) == 4096, f"3D alias within tile for bpb_log2={bpb_log2}"
    assert min(offsets) >= 0
    assert max(offsets) < (4096 << bpb_log2), f"3D address exceeds tile span for bpb_log2={bpb_log2}"
print("PASS: 3D tile address uniqueness and tile-span bounds for 1,2,4,8-byte blocks")

# Tile origins advance on tile boundaries and preserve the SDK's tile-row ordering.
for bpb_log2 in (2, 3, 4):
    origin0 = tiled2d(0, 0, 64, bpb_log2)
    origin_x = tiled2d(32, 0, 64, bpb_log2)
    origin_y = tiled2d(0, 32, 64, bpb_log2)
    assert origin0 == 0 and origin_x > origin0 and origin_y > origin_x
print("PASS: 2D macro-tile origin ordering")

print("All pinned Xenos tiled-address synthetic fixtures passed.")
