#!/usr/bin/env python3
"""Guard the pinned GTA V texture host-format policy used by the Android Mali fallback."""
from pathlib import Path
import re
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: test-android-texture-policy.py PATH_TO_TEXTURES_CPP")
source = Path(sys.argv[1]).read_text(encoding="utf-8")

def require(pattern: str, label: str) -> None:
    if not re.search(pattern, source, re.S):
        raise SystemExit(f"FAIL: {label}")
    print(f"PASS: {label}")

require(r"#if\s+\(defined\(__APPLE__\)\s*&&\s*TARGET_OS_IPHONE\)\s*\|\|\s*defined\(__ANDROID__\)\s*constexpr bool kDecodeBC = true;",
        "Android enables CPU BC decode fallback")
for fmt, convert, host, bpb in [
    ("k_DXT1", "kBC1", "R8G8B8A8_UNORM", 64),
    ("k_DXT2_3", "kBC2", "R8G8B8A8_UNORM", 64),
    ("k_DXT4_5", "kBC3", "R8G8B8A8_UNORM", 64),
    ("k_DXT5A", "kBC4", "R8_UNORM", 16),
    ("k_DXN", "kBC5", "R8G8_UNORM", 32),
]:
    pattern = rf"case xenos::TextureFormat::{fmt}:.*?kDecodeBC \? HostFormat\{{RenderFormat::{host}, Convert::{convert}, {bpb}\}}"
    require(pattern, f"{fmt} maps to {host} with {convert} decode")
require(r"static void PackOpaqueTo565.*?#if defined\(__ANDROID__\).*?return;.*?#endif",
        "Android keeps BC1 in RGBA8 pending verified 565 sampling")
require(r"case T::k_DXT5A:\s*return \{0, 0, 0, 0\};",
        "BC4 guest component mapping replicates its single channel")
require(r"case T::k_8_8:.*?case T::k_DXN:.*?return \{0, 1, 1, 1\};",
        "BC5 guest component mapping preserves R/G and replicates G")
print("Android Mali production texture-format policy checks passed.")
