#include <jni.h>
#include "plume_vulkan.h"
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <memory>
#include <sstream>
#include <string>
#include <vector>
#include <exception>
#include <vulkan/vulkan.h>

extern "C" JNIEXPORT jstring JNICALL
Java_org_nativefive_vulkandiagnostic_PlumeVulkanProbe_runNative(JNIEnv* env, jclass) {
    std::ostringstream out;
    out << "PLUME VULKAN BACKEND — ANDROID RUNTIME TEST\n    Stage: 21 explicit host cache maintenance and Plume-vs-Vulkan isolation diagnostics\n";
    out << "Pinned backend: renderbag/plume 0ce184b19270e49236afbb74052a6b267494b86b\n";
    out << "No game files are accessed.\n";
    out << "Stage 21 diagnostic build enables explicit VMA flush/invalidate in the pinned Plume copy.\n\n";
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
            return env->NewStringUTF(out.str().c_str());
        }
        out << "PASS: Plume logical Vulkan device created.\n";
        out << "Device: " << device->getDescription().name << "\n";

        // Query Vulkan copy limits independently of Plume's abstraction.
        VkApplicationInfo vkAppInfo{};
        vkAppInfo.sType = VK_STRUCTURE_TYPE_APPLICATION_INFO;
        vkAppInfo.pApplicationName = "Plume Stage20 Alignment Probe";
        vkAppInfo.applicationVersion = 1;
        vkAppInfo.pEngineName = "Diagnostic";
        vkAppInfo.engineVersion = 1;
        vkAppInfo.apiVersion = VK_API_VERSION_1_1;
        VkInstanceCreateInfo vkInstanceInfo{};
        vkInstanceInfo.sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO;
        vkInstanceInfo.pApplicationInfo = &vkAppInfo;
        VkInstance vkInstance = VK_NULL_HANDLE;
        VkResult vkCreateResult = vkCreateInstance(&vkInstanceInfo, nullptr, &vkInstance);
        if (vkCreateResult == VK_SUCCESS && vkInstance != VK_NULL_HANDLE) {
            uint32_t physicalCount = 0;
            VkResult enumResult = vkEnumeratePhysicalDevices(vkInstance, &physicalCount, nullptr);
            if (enumResult == VK_SUCCESS && physicalCount > 0) {
                std::vector<VkPhysicalDevice> physicalDevices(physicalCount);
                enumResult = vkEnumeratePhysicalDevices(vkInstance, &physicalCount, physicalDevices.data());
                if (enumResult == VK_SUCCESS) {
                    out << "Vulkan physical devices queried: " << physicalCount << "\n";
                    for (uint32_t i = 0; i < physicalCount; ++i) {
                        VkPhysicalDeviceProperties props{};
                        vkGetPhysicalDeviceProperties(physicalDevices[i], &props);
                        out << "Vulkan device " << i << ": " << props.deviceName << "\n";
                        out << "  API version: " << VK_VERSION_MAJOR(props.apiVersion) << "."
                            << VK_VERSION_MINOR(props.apiVersion) << "." << VK_VERSION_PATCH(props.apiVersion) << "\n";
                        out << "  optimalBufferCopyRowPitchAlignment: "
                            << props.limits.optimalBufferCopyRowPitchAlignment << " bytes\n";
                        out << "  optimalBufferCopyOffsetAlignment: "
                            << props.limits.optimalBufferCopyOffsetAlignment << " bytes\n";
                        out << "  nonCoherentAtomSize: "
                            << props.limits.nonCoherentAtomSize << " bytes\n";
                        out << "  minMemoryMapAlignment: "
                            << props.limits.minMemoryMapAlignment << " bytes\n";
                    }
                } else {
                    out << "WARN: vkEnumeratePhysicalDevices failed: " << static_cast<int>(enumResult) << "\n";
                }
            } else {
                out << "WARN: Vulkan instance has no enumerated physical devices (result "
                    << static_cast<int>(enumResult) << ").\n";
            }
            vkDestroyInstance(vkInstance, nullptr);
        } else {
            out << "WARN: independent Vulkan properties query could not create instance (result "
                << static_cast<int>(vkCreateResult) << ").\n";
        }
        std::unique_ptr<plume::RenderCommandQueue> queue =
            device->createCommandQueue(plume::RenderCommandListType::COPY);
        if (!queue) {
            out << "FAIL: Plume COPY command queue creation returned null.\n";
            return env->NewStringUTF(out.str().c_str());
        }
        auto emptyCommands = queue->createCommandList();
        auto emptyFence = device->createCommandFence();
        if (!emptyCommands || !emptyFence) {
            out << "FAIL: Plume command list or fence creation returned null.\n";
            return env->NewStringUTF(out.str().c_str());
        }
        emptyCommands->begin();
        emptyCommands->end();
        queue->executeCommandLists(emptyCommands.get(), emptyFence.get());
        queue->waitForCommandFence(emptyFence.get());
        out << "PASS: Plume COPY command list recorded, submitted and completed.\n";

        struct TestCase { uint32_t width, height, mipLevels, pitchAlignment; uint64_t uploadOffset, readbackOffset; const char *label; };
        const TestCase cases[] = {
            {1, 1, 1, 1, 64, 128, "1x1 tight control"},
            {7, 5, 1, 1, 64, 128, "7x5 tight control"},
            {7, 5, 1, 4, 64, 128, "7x5 padded 32-byte pitch baseline"},
            {7, 5, 1, 16, 256, 512, "7x5 padded 64-byte pitch isolated"},
            {13, 9, 1, 1, 64, 128, "13x9 tight 52-byte pitch"},
            {13, 9, 1, 14, 64, 128, "13x9 padded 56-byte pitch"},
            {13, 9, 1, 15, 64, 128, "13x9 padded 60-byte pitch"},
            {13, 9, 1, 16, 64, 128, "13x9 padded 64-byte pitch"},
            {13, 9, 1, 16, 192, 320, "13x9 64-byte pitch shifted offsets"},
            {16, 8, 5, 16, 64, 128, "16x8 full mip chain 64-byte pitch"},
            {16, 8, 1, 16, 64, 128, "isolated mip 0: 16x8"},
            {8, 4, 1, 16, 64, 128, "isolated mip 1: 8x4"},
            {4, 2, 1, 16, 64, 128, "isolated mip 2: 4x2"},
            {2, 1, 1, 16, 64, 128, "isolated mip 3: 2x1"},
            {1, 1, 1, 16, 64, 128, "isolated mip 4: 1x1"}
        };
        uint32_t totalBytesCompared = 0;
        uint32_t totalMipsPassed = 0;
        uint32_t failedCases = 0;
        const auto format = plume::RenderFormat::R8G8B8A8_UNORM;

        for (const TestCase &tc : cases) {
            auto texture = device->createTexture(plume::RenderTextureDesc::Texture2D(
                tc.width, tc.height, tc.mipLevels, format));
            if (!texture) {
                out << "FAIL: texture allocation: " << tc.label << "\n";
                ++failedCases;
                continue;
            }

            struct Mip { uint32_t width, height, rowWidth; uint64_t offset, size; };
            std::vector<Mip> mips;
            uint64_t totalSize = 0;
            for (uint32_t level = 0; level < tc.mipLevels; ++level) {
                const uint32_t w = std::max(1u, tc.width >> level);
                const uint32_t h = std::max(1u, tc.height >> level);
                const uint32_t pitch = ((w + tc.pitchAlignment - 1) / tc.pitchAlignment) * tc.pitchAlignment;
                totalSize = (totalSize + 63u) & ~uint64_t(63u);
                const uint64_t bytes = uint64_t(pitch) * h * 4u;
                mips.push_back({w, h, pitch, totalSize, bytes});
                totalSize += bytes;
            }
            // Distinct non-zero, 64-byte-aligned offsets expose offset handling.
            const uint64_t uploadBase = tc.uploadOffset;
            const uint64_t readbackBase = tc.readbackOffset;
            const uint64_t bufferSize = std::max(uploadBase, readbackBase) + totalSize + 64;
            auto upload = device->createBuffer(plume::RenderBufferDesc::UploadBuffer(bufferSize));
            auto readback = device->createBuffer(plume::RenderBufferDesc::ReadbackBuffer(bufferSize));
            if (!upload || !readback) {
                out << "FAIL: staging allocation: " << tc.label << "\n";
                ++failedCases;
                continue;
            }

            std::vector<uint8_t> uploadBytes(static_cast<size_t>(bufferSize), 0xA5);
            for (uint32_t level = 0; level < mips.size(); ++level) {
                const auto &m = mips[level];
                for (uint32_t y = 0; y < m.height; ++y) {
                    for (uint32_t x = 0; x < m.width; ++x) {
                        const uint64_t at = uploadBase + m.offset + (uint64_t(y) * m.rowWidth + x) * 4u;
                        for (uint32_t c = 0; c < 4; ++c)
                            uploadBytes[static_cast<size_t>(at + c)] =
                                static_cast<uint8_t>((x * 17u + y * 29u + level * 43u + c * 61u + 7u) & 0xffu);
                    }
                }
            }

            plume::RenderRange uploadRange(0, bufferSize);
            void *uploadMap = upload->map(0, &uploadRange);
            if (!uploadMap) {
                out << "FAIL: upload map: " << tc.label << "\n";
                ++failedCases;
                continue;
            }
            std::memcpy(uploadMap, uploadBytes.data(), uploadBytes.size());
            upload->unmap(0, &uploadRange);

            auto commands = queue->createCommandList();
            auto fence = device->createCommandFence();
            if (!commands || !fence) {
                out << "FAIL: command allocation: " << tc.label << "\n";
                ++failedCases;
                continue;
            }
            commands->begin();
            commands->barriers(plume::RenderBarrierStage::COPY,
                plume::RenderTextureBarrier(texture.get(), plume::RenderTextureLayout::COPY_DEST));
            for (uint32_t level = 0; level < mips.size(); ++level) {
                const auto &m = mips[level];
                commands->copyTextureRegion(
                    plume::RenderTextureCopyLocation::Subresource(texture.get(), level),
                    plume::RenderTextureCopyLocation::PlacedFootprint(
                        upload.get(), format, m.width, m.height, 1, m.rowWidth, uploadBase + m.offset));
            }
            commands->barriers(plume::RenderBarrierStage::COPY,
                plume::RenderTextureBarrier(texture.get(), plume::RenderTextureLayout::COPY_SOURCE));
            for (uint32_t level = 0; level < mips.size(); ++level) {
                const auto &m = mips[level];
                commands->copyTextureRegion(
                    plume::RenderTextureCopyLocation::PlacedFootprint(
                        readback.get(), format, m.width, m.height, 1, m.rowWidth, readbackBase + m.offset),
                    plume::RenderTextureCopyLocation::Subresource(texture.get(), level));
            }
            commands->end();
            queue->executeCommandLists(commands.get(), fence.get());
            queue->waitForCommandFence(fence.get());

            plume::RenderRange readbackRange(0, bufferSize);
            void *readbackMap = readback->map(0, &readbackRange);
            if (!readbackMap) {
                out << "FAIL: readback map: " << tc.label << "\n";
                ++failedCases;
                continue;
            }
            const auto *actual = static_cast<const uint8_t *>(readbackMap);
            uint32_t mismatches = 0;
            uint32_t firstMip = 0, firstRow = 0, firstColumn = 0, firstChannel = 0;
            uint8_t firstActual = 0, firstExpected = 0;
            std::vector<uint32_t> rowMismatches;
            std::vector<uint32_t> mipMismatches(mips.size(), 0);
            for (uint32_t level = 0; level < mips.size(); ++level) {
                const auto &m = mips[level];
                for (uint32_t y = 0; y < m.height; ++y) {
                    uint32_t rowErrors = 0;
                    for (uint32_t x = 0; x < m.width; ++x) {
                        for (uint32_t c = 0; c < 4; ++c) {
                            const uint64_t srcAt = uploadBase + m.offset + (uint64_t(y) * m.rowWidth + x) * 4u + c;
                            const uint64_t dstAt = readbackBase + m.offset + (uint64_t(y) * m.rowWidth + x) * 4u + c;
                            const uint8_t expected = uploadBytes[static_cast<size_t>(srcAt)];
                            const uint8_t got = actual[dstAt];
                            if (got != expected) {
                                if (mismatches == 0) {
                                    firstMip = level; firstRow = y; firstColumn = x; firstChannel = c;
                                    firstActual = got; firstExpected = expected;
                                }
                                ++mismatches;
                                ++rowErrors;
                                ++mipMismatches[level];
                            }
                        }
                    }
                    rowMismatches.push_back(rowErrors);
                }
            }
            readback->unmap(0, &readbackRange);

            if (mismatches) {
                ++failedCases;
                out << "FAIL: " << tc.label << " (" << tc.width << "x" << tc.height
                    << ", row pitch " << mips[0].rowWidth * 4u << " bytes, upload offset "
                    << uploadBase << ", readback offset " << readbackBase << ") mismatches: "
                    << mismatches << "\n";
                out << "First mismatch: mip " << firstMip << " row " << firstRow << ", pixel " << firstColumn
                    << ", channel " << firstChannel << ", actual="
                    << static_cast<uint32_t>(firstActual) << ", expected="
                    << static_cast<uint32_t>(firstExpected) << "\n";
                out << "Per-row mismatches:";
                for (uint32_t n : rowMismatches) out << " " << n;
                out << "\nMip mismatches:";
                for (uint32_t n : mipMismatches) out << " " << n;
                out << "\n";
                continue;
            }

            uint32_t meaningful = 0;
            for (const auto &m : mips) meaningful += m.width * m.height * 4u;
            totalBytesCompared += meaningful;
            totalMipsPassed += tc.mipLevels;
            out << "PASS: " << tc.label << ", " << tc.mipLevels
                << " mip(s), pitch " << mips[0].rowWidth * 4u
                << " bytes, non-zero offsets, " << meaningful << " pixel bytes, 0 mismatches.\n";
        }

        out << "Plume transfer cases passed: " << (sizeof(cases) / sizeof(cases[0]) - failedCases)
            << "/" << (sizeof(cases) / sizeof(cases[0])) << "\n";
        out << "Verified mip subresources: " << totalMipsPassed
            << "; meaningful bytes compared: " << totalBytesCompared << "\n";
        if (failedCases == 0)
            out << "PLUME VULKAN ANDROID PITCH/OFFSET/MIP TEST PASSED\n";
        else
            out << "PLUME VULKAN ANDROID PITCH/OFFSET/MIP TEST FAILED\n";
        out << "Diagnostic only: no game data, BC-compressed Plume formats, or GTA V rendering.\n";
    } catch (const std::exception& error) {
        out << "FAIL: C++ exception: " << error.what() << "\n";
    } catch (...) {
        out << "FAIL: unknown C++ exception.\n";
    }
    return env->NewStringUTF(out.str().c_str());
}
