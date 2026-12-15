#include <jni.h>
#include "plume_vulkan.h"
#include <memory>
#include <sstream>
#include <string>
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
        out << "PLUME VULKAN ANDROID BACKEND SMOKE TEST PASSED\n";
        out << "Not tested: texture allocation/copy/readback, GTA V texture cache, shaders, or game rendering.\n";
    } catch (const std::exception& error) {
        out << "FAIL: C++ exception: " << error.what() << "\n";
    } catch (...) {
        out << "FAIL: unknown C++ exception.\n";
    }
    return env->NewStringUTF(out.str().c_str());
}
