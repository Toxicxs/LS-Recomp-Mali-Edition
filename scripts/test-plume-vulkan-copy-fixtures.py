#!/usr/bin/env python3
"""Source-derived fixtures for the exact pinned Plume Vulkan copy branches."""
from __future__ import annotations
import sys
from pathlib import Path

def require(label: str, condition: bool) -> None:
    if not condition:
        raise SystemExit(f"FAIL {label}")
    print(f"PASS {label}")

def body_between(source: str, start: str, end: str) -> str:
    a = source.find(start)
    if a < 0:
        raise SystemExit(f"FAIL missing Plume source anchor: {start}")
    b = source.find(end, a + len(start))
    if b < 0:
        raise SystemExit(f"FAIL missing Plume source end anchor: {end}")
    return source[a:b]

def round_blocks(texels: int, block_width: int) -> int:
    return ((texels + block_width - 1) // block_width) * block_width

def upload_mapping(offset: int, row_width: int, height: int, block_width: int,
                   mip: int, layer: int, xyz: tuple[int, int, int],
                   extent: tuple[int, int, int]) -> dict[str, object]:
    return {"bufferOffset": offset,
            "bufferRowLength": round_blocks(row_width, block_width),
            "bufferImageHeight": round_blocks(height, block_width),
            "mipLevel": mip, "baseArrayLayer": layer,
            "imageOffset": xyz, "imageExtent": extent}

def readback_mapping(offset: int, row_width: int, height: int,
                     block_width: int, block_size: int,
                     xyz: tuple[int, int, int], mip: int, layer: int,
                     src_box: tuple[int, int, int, int, int, int] | None,
                     texture_extent: tuple[int, int, int]) -> dict[str, object]:
    row_length = round_blocks(row_width, block_width)
    image_height = round_blocks(height, block_width)
    bytes_per_row = (row_length // block_width) * block_size
    bytes_per_image = bytes_per_row * (image_height // block_width)
    x, y, z = xyz
    buffer_offset = (offset + z * bytes_per_image
                     + (y // block_width) * bytes_per_row
                     + (x // block_width) * block_size)
    if src_box is None:
        image_offset = (0, 0, 0)
        image_extent = tuple(max(v >> mip, 1) for v in texture_extent)
    else:
        left, top, front, right, bottom, back = src_box
        image_offset = (left, top, front)
        image_extent = (right-left, bottom-top, back-front)
    return {"bufferOffset": buffer_offset, "bufferRowLength": row_length,
            "bufferImageHeight": image_height, "mipLevel": mip,
            "baseArrayLayer": layer, "imageOffset": image_offset,
            "imageExtent": image_extent, "bytesPerRow": bytes_per_row,
            "bytesPerImage": bytes_per_image}

def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: test-plume-vulkan-copy-fixtures.py plume_vulkan.cpp")
    source = Path(sys.argv[1]).read_text()
    method = body_between(source, "void VulkanCommandList::copyTextureRegion(",
                          "void VulkanCommandList::copyBuffer(")
    upload = body_between(method,
        "if ((dstLocation.type == RenderTextureCopyType::SUBRESOURCE) && (srcLocation.type == RenderTextureCopyType::PLACED_FOOTPRINT))",
        "else if ((dstLocation.type == RenderTextureCopyType::PLACED_FOOTPRINT)")
    readback = body_between(method,
        "else if ((dstLocation.type == RenderTextureCopyType::PLACED_FOOTPRINT) && (srcLocation.type == RenderTextureCopyType::SUBRESOURCE))",
        "else {\n            VkImageCopy imageCopy = {};")

    upload_tokens = [
        "imageCopy.bufferOffset = srcLocation.placedFootprint.offset;",
        "imageCopy.bufferRowLength = ((srcLocation.placedFootprint.rowWidth + blockWidth - 1) / blockWidth) * blockWidth;",
        "imageCopy.bufferImageHeight = ((srcLocation.placedFootprint.height + blockWidth - 1) / blockWidth) * blockWidth;",
        "imageCopy.imageSubresource.baseArrayLayer = dstLocation.subresource.arrayIndex;",
        "imageCopy.imageSubresource.mipLevel = dstLocation.subresource.mipLevel;",
        "imageCopy.imageOffset.x = dstX;", "imageCopy.imageOffset.y = dstY;",
        "imageCopy.imageOffset.z = dstZ;",
        "imageCopy.imageExtent.width = srcLocation.placedFootprint.width;",
        "imageCopy.imageExtent.height = srcLocation.placedFootprint.height;",
        "imageCopy.imageExtent.depth = srcLocation.placedFootprint.depth;",
        "vkCmdCopyBufferToImage"]
    for token in upload_tokens:
        require("production upload mapping: " + token, token in upload)

    readback_tokens = [
        "const uint32_t bytesPerRow = ((dstLocation.placedFootprint.rowWidth + blockWidth - 1) / blockWidth) * blockSize;",
        "const uint32_t bytesPerImage = bytesPerRow * ((dstLocation.placedFootprint.height + blockWidth - 1) / blockWidth);",
        "imageCopy.bufferOffset = dstLocation.placedFootprint.offset + dstZ * bytesPerImage + (dstY / blockWidth) * bytesPerRow + (dstX / blockWidth) * blockSize;",
        "imageCopy.bufferRowLength = ((dstLocation.placedFootprint.rowWidth + blockWidth - 1) / blockWidth) * blockWidth;",
        "imageCopy.bufferImageHeight = ((dstLocation.placedFootprint.height + blockWidth - 1) / blockWidth) * blockWidth;",
        "imageCopy.imageSubresource.baseArrayLayer = srcLocation.subresource.arrayIndex;",
        "imageCopy.imageSubresource.mipLevel = srcLocation.subresource.mipLevel;",
        "imageCopy.imageOffset.x = srcBox != nullptr ? srcBox->left : 0;",
        "imageCopy.imageOffset.y = srcBox != nullptr ? srcBox->top : 0;",
        "imageCopy.imageOffset.z = srcBox != nullptr ? srcBox->front : 0;",
        "vkCmdCopyImageToBuffer"]
    for token in readback_tokens:
        require("production readback mapping: " + token, token in readback)

    rgba = upload_mapping(16, 5, 3, 1, 2, 1, (1, 2, 0), (5, 3, 1))
    require("RGBA8 upload preserves offset, row pitch, mip/layer and extent",
        rgba == {"bufferOffset":16,"bufferRowLength":5,"bufferImageHeight":3,
                 "mipLevel":2,"baseArrayLayer":1,"imageOffset":(1,2,0),
                 "imageExtent":(5,3,1)})
    bc1 = upload_mapping(64, 7, 5, 4, 1, 3, (0,0,0), (7,5,1))
    require("BC1 upload rounds row width and height to 4x4 blocks",
        bc1["bufferRowLength"] == 8 and bc1["bufferImageHeight"] == 8
        and bc1["bufferOffset"] == 64 and bc1["mipLevel"] == 1
        and bc1["baseArrayLayer"] == 3)

    r8 = readback_mapping(128,7,5,1,1,(2,3,1),2,4,
                          (1,2,0,5,6,1),(32,16,4))
    require("R8 readback computes row/image pitch, xyz offset, mip/layer and srcBox",
        r8["bytesPerRow"] == 7 and r8["bytesPerImage"] == 35
        and r8["bufferOffset"] == 128+35+3*7+2
        and r8["imageOffset"] == (1,2,0) and r8["imageExtent"] == (4,4,1)
        and r8["mipLevel"] == 2 and r8["baseArrayLayer"] == 4)
    rg8 = readback_mapping(32,7,5,1,2,(3,2,0),1,2,None,(16,8,1))
    require("RG8 readback uses two bytes per texel and mip-derived full extent",
        rg8["bytesPerRow"] == 14 and rg8["bytesPerImage"] == 70
        and rg8["bufferOffset"] == 32+2*14+3*2
        and rg8["imageOffset"] == (0,0,0) and rg8["imageExtent"] == (8,4,1))
    bc3 = readback_mapping(256,9,7,4,16,(4,4,0),0,5,
                           (0,0,0,8,4,1),(16,8,1))
    require("BC3 readback computes block pitches and block-coordinate offsets",
        bc3["bytesPerRow"] == 48 and bc3["bytesPerImage"] == 96
        and bc3["bufferOffset"] == 256+48+16
        and bc3["bufferRowLength"] == 12 and bc3["bufferImageHeight"] == 8
        and bc3["imageExtent"] == (8,4,1))

    print("Pinned Plume Vulkan copy mapping fixtures passed.")
    print("Scope: exact pinned source mapping + deterministic arithmetic fixtures; no Plume binary or GPU execution.")

if __name__ == "__main__":
    main()
