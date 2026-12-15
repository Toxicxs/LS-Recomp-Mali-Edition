#!/usr/bin/env python3
"""Guard the pinned Plume Vulkan buffer-to-image upload contract.

This is source-level integration protection plus independent row-footprint fixtures.
It does not execute Vulkan or prove a device image is visually correct.
"""
from __future__ import annotations
import sys
from pathlib import Path


def section(source: str, start: str, end: str) -> str:
    a = source.find(start)
    if a < 0:
        raise SystemExit(f"FAIL missing source anchor: {start}")
    b = source.find(end, a + len(start))
    if b < 0:
        raise SystemExit(f"FAIL missing end anchor: {end}")
    return source[a:b]


def expect(label: str, condition: bool) -> None:
    if not condition:
        raise SystemExit(f"FAIL {label}")
    print(f"PASS {label}")


def blocks(extent: int, block: int) -> int:
    return (extent + block - 1) // block


def footprint(width: int, height: int, block_width: int,
              bytes_per_block: int, alignment: int = 4) -> tuple[int, int, int]:
    row_blocks = blocks(width, block_width)
    row_bytes = row_blocks * bytes_per_block
    row_pitch = (row_bytes + alignment - 1) // alignment * alignment
    rows = blocks(height, block_width)
    return row_blocks, row_pitch, rows


def main() -> None:
    if len(sys.argv) != 4:
        raise SystemExit("usage: test-plume-vulkan-texture-upload.py plume_vulkan.cpp plume_vulkan.h plume_render_interface_types.h")
    cpp, header, types = (Path(p).read_text() for p in sys.argv[1:])

    texture_ctor = section(cpp, "VulkanTexture::VulkanTexture(VulkanDevice *device, VulkanPool *pool",
                           "VulkanTexture::VulkanTexture(VulkanDevice *device, VkImage image)")
    expect("Vulkan images are created with transfer-destination and sampled usage",
           "VK_IMAGE_USAGE_TRANSFER_DST_BIT" in texture_ctor and
           "VK_IMAGE_USAGE_SAMPLED_BIT" in texture_ctor)

    copy = section(cpp, "void VulkanCommandList::copyTextureRegion(",
                   "void VulkanCommandList::copyBuffer(")
    upload = section(copy, "RenderTextureCopyType::SUBRESOURCE) && (srcLocation.type == RenderTextureCopyType::PLACED_FOOTPRINT)",
                     "else if ((dstLocation.type == RenderTextureCopyType::PLACED_FOOTPRINT)")
    expect("placed-footprint uploads use staging-buffer offset",
           "imageCopy.bufferOffset = srcLocation.placedFootprint.offset;" in upload)
    expect("placed-footprint uploads preserve destination mip and array layer",
           "dstLocation.subresource.mipLevel" in upload and
           "dstLocation.subresource.arrayIndex" in upload)
    expect("placed-footprint uploads use explicit dimensions and issue buffer-to-image copy",
           "srcLocation.placedFootprint.width" in upload and
           "srcLocation.placedFootprint.height" in upload and
           "srcLocation.placedFootprint.depth" in upload and
           "vkCmdCopyBufferToImage" in upload)
    expect("Vulkan upload sets row length and image height from footprint",
           "imageCopy.bufferRowLength" in upload and
           "imageCopy.bufferImageHeight" in upload)

    barriers = section(cpp, "void VulkanCommandList::barriers(",
                       "void VulkanCommandList::dispatch(")
    expect("texture barriers transition image layouts before/after transfer",
           "VkImageMemoryBarrier" in barriers and
           "oldLayout = toImageLayout" in barriers and
           "newLayout = toImageLayout" in barriers and
           "vkCmdPipelineBarrier" in barriers)

    expect("Plume exposes placed-footprint offset, dimensions and row width",
           "uint32_t rowWidth;" in types and "uint64_t offset;" in types and
           "PlacedFootprint(const RenderBuffer *buffer" in types)
    expect("Plume texture API includes mip-level and array-layer subresource selectors",
           "uint32_t mipLevel;" in types and "uint32_t arrayIndex;" in types)
    expect("Vulkan texture stores mip count and array-layer count",
           "imageInfo.mipLevels = desc.mipLevels;" in texture_ctor and
           "imageInfo.arrayLayers = desc.arraySize;" in texture_ctor)
    expect("Vulkan backend declares the upload implementation",
           "copyTextureRegion(" in header)

    # Independent expected row-layout examples. RGBA8/R8/RG8 are uncompressed
    # after the Android BC CPU fallback, so the upload path uses 1x1 blocks.
    expect("RGBA8 7x5 upload row footprint",
           footprint(7, 5, 1, 4) == (7, 28, 5))
    expect("R8 7x5 upload row footprint",
           footprint(7, 5, 1, 1) == (7, 8, 5))
    expect("RG8 7x5 upload row footprint",
           footprint(7, 5, 1, 2) == (7, 16, 5))
    expect("native BC1 7x5 row footprint reference",
           footprint(7, 5, 4, 8) == (2, 16, 2))
    expect("native BC3 7x5 row footprint reference",
           footprint(7, 5, 4, 16) == (2, 32, 2))

    print("Pinned Plume Vulkan texture-upload contract checks passed.")


if __name__ == "__main__":
    main()
