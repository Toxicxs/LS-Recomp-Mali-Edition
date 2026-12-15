#include <jni.h>
#include "plume_vulkan.h"
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
#include <memory>
#include <sstream>
#include <string>
#include <vector>
#include <exception>

extern "C" JNIEXPORT jstring JNICALL
Java_org_nativefive_vulkandiagnostic_PlumeVulkanProbe_runNative(JNIEnv* env, jclass) {
    std::ostringstream out;
    out << "PLUME VULKAN BACKEND — ANDROID RUNTIME TEST\n";
    out << "Pinned backend: renderbag/plume 0ce184b19270e49236afbb74052a6b267494b86b\n";
    out << "No game files are accessed.\n\n";
    try {
        plume::VulkanInterface renderInterface;
        if (!renderInterface.isValid()) {
            out << "FAIL: Plume VulkanInterface could not initialize.\n";
            return env->NewStringUTF(out.str().c_str());
        }
        out << "PASS: Plume Vulkan instance initialized.\n";
        out << "Enumerated devices: " << renderInterface.getDeviceNames().size() << "\n";
        std::unique_ptr<plume::RenderDevice> device = renderInterface.createDevice(std::string{});
        if (!device) {
            out << "FAIL: Plume could not create a logical Vulkan device.\n";
            out << "Required device extensions/features or queue setup may be incompatible.\n";
            return env->NewStringUTF(out.str().c_str());
        }
        out << "PASS: Plume logical Vulkan device created.\n";
        out << "Device: " << device->getDescription().name << "\n";
        std::unique_ptr<plume::RenderCommandQueue> queue =
            device->createCommandQueue(plume::RenderCommandListType::COPY);
        if (!queue) {
            out << "FAIL: Plume COPY command queue creation returned null.\n";
            return env->NewStringUTF(out.str().c_str());
        }
        std::unique_ptr<plume::RenderCommandList> commands = queue->createCommandList();
        std::unique_ptr<plume::RenderCommandFence> fence = device->createCommandFence();
        if (!commands || !fence) {
            out << "FAIL: Plume command list or fence creation returned null.\n";
            return env->NewStringUTF(out.str().c_str());
        }
        commands->begin();
        commands->end();
        queue->executeCommandLists(commands.get(), fence.get());
        queue->waitForCommandFence(fence.get());
        out << "PASS: Plume COPY command list recorded, submitted and completed.\n";

        // Stage 17: exercise Plume's real texture-copy path across non-square,
        // odd-sized and mipmapped RGBA8 subresources using synthetic bytes only.
        struct TextureCase { uint32_t width; uint32_t height; uint32_t mipLevels; const char *label; };
        const TextureCase cases[] = {
            {1, 1, 1, "1x1"},
            {7, 5, 1, "7x5 odd/non-square"},
            {13, 9, 1, "13x9 odd/non-square"},
            {16, 8, 5, "16x8 mip chain"}
        };
        uint32_t totalBytesVerified = 0;
        uint32_t totalMipsVerified = 0;
        for (const TextureCase &testCase : cases) {
            const auto format = plume::RenderFormat::R8G8B8A8_UNORM;
            auto texture = device->createTexture(plume::RenderTextureDesc::Texture2D(
                testCase.width, testCase.height, testCase.mipLevels, format));
            if (!texture) {
                out << "FAIL: Plume texture allocation failed for " << testCase.label << ".\\n";
                return env->NewStringUTF(out.str().c_str());
            }

            struct MipRecord { uint32_t width; uint32_t height; uint64_t offset; uint64_t size; };
            std::vector<MipRecord> mips;
            uint64_t totalSize = 0;
            for (uint32_t mip = 0; mip < testCase.mipLevels; ++mip) {
                const uint32_t mipWidth = std::max(1u, testCase.width >> mip);
                const uint32_t mipHeight = std::max(1u, testCase.height >> mip);
                totalSize = (totalSize + 15u) & ~uint64_t(15u);
                const uint64_t mipSize = uint64_t(mipWidth) * mipHeight * 4u;
                mips.push_back({mipWidth, mipHeight, totalSize, mipSize});
                totalSize += mipSize;
            }
            auto upload = device->createBuffer(plume::RenderBufferDesc::UploadBuffer(totalSize));
            auto readback = device->createBuffer(plume::RenderBufferDesc::ReadbackBuffer(totalSize));
            if (!upload || !readback) {
                out << "FAIL: Plume staging buffer allocation failed for " << testCase.label << ".\\n";
                return env->NewStringUTF(out.str().c_str());
            }
            std::vector<uint8_t> expected(static_cast<size_t>(totalSize), 0);
            for (uint32_t mip = 0; mip < mips.size(); ++mip) {
                const auto &record = mips[mip];
                for (uint64_t i = 0; i < record.size; ++i) {
                    expected[static_cast<size_t>(record.offset + i)] =
                        static_cast<uint8_t>((i * 37u + mip * 53u + record.width * 3u + record.height * 7u) & 0xffu);
                }
            }
            plume::RenderRange fullRange(0, totalSize);
            void *uploadMemory = upload->map(0, &fullRange);
            if (!uploadMemory) {
                out << "FAIL: Plume upload map failed for " << testCase.label << ".\\n";
                return env->NewStringUTF(out.str().c_str());
            }
            std::memcpy(uploadMemory, expected.data(), static_cast<size_t>(totalSize));
            upload->unmap(0, &fullRange);

            commands = queue->createCommandList();
            fence = device->createCommandFence();
            if (!commands || !fence) {
                out << "FAIL: Plume transfer command allocation failed for " << testCase.label << ".\\n";
                return env->NewStringUTF(out.str().c_str());
            }
            commands->begin();
            commands->barriers(plume::RenderBarrierStage::COPY,
                plume::RenderTextureBarrier(texture.get(), plume::RenderTextureLayout::COPY_DEST));
            for (uint32_t mip = 0; mip < mips.size(); ++mip) {
                const auto &record = mips[mip];
                commands->copyTextureRegion(
                    plume::RenderTextureCopyLocation::Subresource(texture.get(), mip),
                    plume::RenderTextureCopyLocation::PlacedFootprint(
                        upload.get(), format, record.width, record.height, 1, record.width, record.offset));
            }
            commands->barriers(plume::RenderBarrierStage::COPY,
                plume::RenderTextureBarrier(texture.get(), plume::RenderTextureLayout::COPY_SOURCE));
            for (uint32_t mip = 0; mip < mips.size(); ++mip) {
                const auto &record = mips[mip];
                commands->copyTextureRegion(
                    plume::RenderTextureCopyLocation::PlacedFootprint(
                        readback.get(), format, record.width, record.height, 1, record.width, record.offset),
                    plume::RenderTextureCopyLocation::Subresource(texture.get(), mip));
            }
            commands->end();
            queue->executeCommandLists(commands.get(), fence.get());
            queue->waitForCommandFence(fence.get());

            void *readbackMemory = readback->map(0, &fullRange);
            if (!readbackMemory) {
                out << "FAIL: Plume readback map failed for " << testCase.label << ".\\n";
                return env->NewStringUTF(out.str().c_str());
            }
            const auto *actual = static_cast<const uint8_t *>(readbackMemory);
            uint32_t mismatches = 0;
            uint64_t firstMismatch = 0;
            for (const auto &record : mips) {
                for (uint64_t i = 0; i < record.size; ++i) {
                    const uint64_t index = record.offset + i;
                    if (actual[index] != expected[static_cast<size_t>(index)]) {
                        if (mismatches == 0) firstMismatch = index;
                        ++mismatches;
                    }
                }
            }
            readback->unmap(0, &fullRange);
            if (mismatches != 0) {
                out << "FAIL: " << testCase.label << " readback mismatches: " << mismatches
                    << ", first byte offset: " << firstMismatch << ".\\n";
                return env->NewStringUTF(out.str().c_str());
            }
            totalBytesVerified += static_cast<uint32_t>(totalSize);
            totalMipsVerified += testCase.mipLevels;
            out << "PASS: Plume " << testCase.label << " texture upload/readback, "
                << testCase.mipLevels << " mip(s), " << totalSize << " staging bytes, 0 mismatches.\\n";
        }
        out << "PLUME VULKAN ANDROID MULTI-EXTENT/MIP TRANSFER TEST PASSED\\n";
        out << "Verified mip subresources: " << totalMipsVerified
            << "; meaningful bytes compared: " << totalBytesVerified << ".\\n";
        out << "Not tested: BC-compressed Plume formats, GTA V texture cache, or game rendering.\\n";
    } catch (const std::exception& error) {
        out << "FAIL: C++ exception: " << error.what() << "\n";
    } catch (...) {
        out << "FAIL: unknown C++ exception.\n";
    }
    return env->NewStringUTF(out.str().c_str());
}
