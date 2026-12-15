#include <jni.h>
#include "plume_vulkan.h"
#include <array>
#include <cstdint>
#include <cstring>
#include <memory>
#include <sstream>
#include <string>
#include <exception>

extern "C" JNIEXPORT jstring JNICALL
Java_org_nativefive_vulkandiagnostic_PlumeVulkanProbe_runNative(JNIEnv* env, jclass) {
    std::ostringstream out;
    out << "PLUME VULKAN BACKEND — ANDROID RUNTIME TEST\\n";
    out << "Pinned backend: renderbag/plume 0ce184b19270e49236afbb74052a6b267494b86b\\n";
    out << "No game files are accessed.\\n\\n";
    try {
        plume::VulkanInterface renderInterface;
        if (!renderInterface.isValid()) {
            out << "FAIL: Plume VulkanInterface could not initialize.\\n";
            return env->NewStringUTF(out.str().c_str());
        }
        out << "PASS: Plume Vulkan instance initialized.\\n";
        out << "Enumerated devices: " << renderInterface.getDeviceNames().size() << "\\n";
        std::unique_ptr<plume::RenderDevice> device = renderInterface.createDevice(std::string{});
        if (!device) {
            out << "FAIL: Plume could not create a logical Vulkan device.\\n";
            out << "Required device extensions/features or queue setup may be incompatible.\\n";
            return env->NewStringUTF(out.str().c_str());
        }
        out << "PASS: Plume logical Vulkan device created.\\n";
        out << "Device: " << device->getDescription().name << "\\n";
        std::unique_ptr<plume::RenderCommandQueue> queue =
            device->createCommandQueue(plume::RenderCommandListType::COPY);
        if (!queue) {
            out << "FAIL: Plume COPY command queue creation returned null.\\n";
            return env->NewStringUTF(out.str().c_str());
        }
        std::unique_ptr<plume::RenderCommandList> commands = queue->createCommandList();
        std::unique_ptr<plume::RenderCommandFence> fence = device->createCommandFence();
        if (!commands || !fence) {
            out << "FAIL: Plume command list or fence creation returned null.\\n";
            return env->NewStringUTF(out.str().c_str());
        }
        commands->begin();
        commands->end();
        queue->executeCommandLists(commands.get(), fence.get());
        queue->waitForCommandFence(fence.get());
        out << "PASS: Plume COPY command list recorded, submitted and completed.\\n";

        // Stage 16: upload a deterministic RGBA8 pattern to a Plume texture,
        // copy it back into a readback buffer, and compare every byte.
        constexpr uint32_t width = 4;
        constexpr uint32_t height = 4;
        constexpr uint64_t byteCount = uint64_t(width) * height * 4;
        const plume::RenderFormat format = plume::RenderFormat::R8G8B8A8_UNORM;
        auto texture = device->createTexture(
            plume::RenderTextureDesc::Texture2D(width, height, 1, format));
        auto upload = device->createBuffer(plume::RenderBufferDesc::UploadBuffer(byteCount));
        auto readback = device->createBuffer(plume::RenderBufferDesc::ReadbackBuffer(byteCount));
        if (!texture || !upload || !readback) {
            out << "FAIL: Plume texture or staging buffer allocation returned null.\\n";
            return env->NewStringUTF(out.str().c_str());
        }
        out << "PASS: Plume RGBA8 texture and upload/readback buffers allocated ("
            << width << "x" << height << ", " << byteCount << " bytes).\\n";

        std::array<uint8_t, byteCount> expected{};
        for (uint32_t i = 0; i < expected.size(); ++i) {
            expected[i] = static_cast<uint8_t>((i * 37u + 11u) & 0xffu);
        }
        plume::RenderRange byteRange(0, byteCount);
        void *uploadMemory = upload->map(0, &byteRange);
        if (!uploadMemory) {
            out << "FAIL: Plume upload buffer map returned null.\\n";
            return env->NewStringUTF(out.str().c_str());
        }
        std::memcpy(uploadMemory, expected.data(), byteCount);
        upload->unmap(0, &byteRange);

        commands = queue->createCommandList();
        fence = device->createCommandFence();
        if (!commands || !fence) {
            out << "FAIL: Could not create Plume texture transfer command list or fence.\\n";
            return env->NewStringUTF(out.str().c_str());
        }
        commands->begin();
        commands->barriers(plume::RenderBarrierStage::COPY,
            plume::RenderTextureBarrier(texture.get(), plume::RenderTextureLayout::COPY_DEST));
        commands->copyTextureRegion(
            plume::RenderTextureCopyLocation::Subresource(texture.get()),
            plume::RenderTextureCopyLocation::PlacedFootprint(
                upload.get(), format, width, height, 1, width));
        commands->barriers(plume::RenderBarrierStage::COPY,
            plume::RenderTextureBarrier(texture.get(), plume::RenderTextureLayout::COPY_SOURCE));
        commands->copyTextureRegion(
            plume::RenderTextureCopyLocation::PlacedFootprint(
                readback.get(), format, width, height, 1, width),
            plume::RenderTextureCopyLocation::Subresource(texture.get()));
        commands->end();
        queue->executeCommandLists(commands.get(), fence.get());
        queue->waitForCommandFence(fence.get());
        out << "PASS: Plume texture upload and GPU-to-readback copy completed.\\n";

        void *readbackMemory = readback->map(0, &byteRange);
        if (!readbackMemory) {
            out << "FAIL: Plume readback buffer map returned null.\\n";
            return env->NewStringUTF(out.str().c_str());
        }
        const auto *actual = static_cast<const uint8_t *>(readbackMemory);
        uint32_t mismatches = 0;
        uint32_t firstMismatch = 0;
        for (uint32_t i = 0; i < expected.size(); ++i) {
            if (actual[i] != expected[i]) {
                if (mismatches == 0) firstMismatch = i;
                ++mismatches;
            }
        }
        readback->unmap(0, &byteRange);
        if (mismatches != 0) {
            out << "FAIL: Plume texture readback mismatch count: " << mismatches
                << ", first byte: " << firstMismatch << ".\\n";
            return env->NewStringUTF(out.str().c_str());
        }
        out << "PASS: Plume texture readback verified " << byteCount
            << " bytes, 0 mismatches.\\n";
        out << "PLUME VULKAN ANDROID TEXTURE TRANSFER TEST PASSED\\n";
        out << "Not tested: BC texture paths, GTA V texture cache, shaders, or game rendering.\\n";
    } catch (const std::exception& error) {
        out << "FAIL: C++ exception: " << error.what() << "\\n";
    } catch (...) {
        out << "FAIL: unknown C++ exception.\\n";
    }
    return env->NewStringUTF(out.str().c_str());
}
