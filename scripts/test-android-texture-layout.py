#!/usr/bin/env python3
"""Static regression guards for the pinned production Xenos texture untile path.

These checks prove the pinned loader still calls the expected SDK layout helpers.
They do not replace golden tiled/mip fixtures or a real-device renderer test.
"""
from pathlib import Path
import re
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: test-android-texture-layout.py PATH_TO_TEXTURES_CPP")
source = Path(sys.argv[1]).read_text(encoding="utf-8")

def require(pattern: str, label: str) -> None:
    if not re.search(pattern, source, re.S):
        raise SystemExit(f"FAIL: {label}")
    print(f"PASS: {label}")

require(r"info\.GetMipLocation\(m,\s*&ox,\s*&oy,\s*true\)", "base and mip levels use SDK mip placement")
require(r"info\.GetMipExtent\(m,\s*true\)", "each mip uses SDK mip extent and pitch")
require(r"GetTiledAddressUpperBound2D\(", "tiled source range uses SDK swizzle-aware upper bound")
require(r"GetTiledOffset2D\(int32_t\(x\),\s*int32_t\(by \+ oy\),\s*pitch_blocks,\s*bpb_log2\)", "2D tiled rows are untiled with SDK Xenos offsets")
require(r"GetTiledOffset3D\(", "3D tiled blocks use SDK volume offsets")
require(r"SwapEndian\(row\.data\(\),\s*row_bytes,\s*info\.endianness\)", "each decoded row applies guest endian mode")
require(r"Swizzle\(info\.format,\s*fetch\.swizzle\)", "guest fetch swizzle is translated to host component mapping")
require(r"if \(off \+ bytes <= src_size\).*?else std::memset\(row\.data\(\) \+ size_t\(bx\) \* bpb, 0, bytes\)", "tiled block reads are bounded by source allocation")
require(r"if \(\(addr & 0x1FFFFFFF\) \+ uint64_t\(src_size\) > 0x20000000\) return false", "mip source range is bounded by guest physical memory")
require(r"mip\.offset = uint32_t\(\(out->data\.size\(\) \+ 15\) & ~size_t\(15\)\)", "decoded mip payloads retain 16-byte host alignment")
require(r"out->mip_count = mip_count", "decoded texture exposes the validated mip count")

print("Pinned production Xenos texture-layout regression checks passed.")
