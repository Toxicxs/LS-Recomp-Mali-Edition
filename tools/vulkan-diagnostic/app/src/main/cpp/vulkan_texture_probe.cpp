#include <jni.h>
#include <vulkan/vulkan.h>

#include <array>
#include <cstdint>
#include <cstring>
#include <sstream>
#include <string>
#include <vector>

namespace {

std::string resultName(VkResult result) {
    std::ostringstream out;
    out << "VkResult " << static_cast<int>(result);
    return out.str();
}

bool memoryType(VkPhysicalDevice physical, uint32_t bits,
                VkMemoryPropertyFlags required, uint32_t* index) {
    VkPhysicalDeviceMemoryProperties props{};
    vkGetPhysicalDeviceMemoryProperties(physical, &props);
    for (uint32_t i = 0; i < props.memoryTypeCount; ++i) {
        if ((bits & (1u << i)) != 0 &&
            (props.memoryTypes[i].propertyFlags & required) == required) {
            *index = i;
            return true;
        }
    }
    return false;
}

} // namespace

extern "C" JNIEXPORT jstring JNICALL
Java_org_nativefive_vulkandiagnostic_VulkanTextureProbe_runNative(
        JNIEnv* env, jclass) {
    std::ostringstream out;
    out << "VULKAN RGBA FOOTPRINT UPLOAD/READBACK TEST\n";
    out << "Synthetic 4x4 RGBA8 mip/layer pattern; no game data is accessed.\n";

    VkInstance instance = VK_NULL_HANDLE;
    VkDevice device = VK_NULL_HANDLE;
    VkBuffer staging = VK_NULL_HANDLE;
    VkDeviceMemory stagingMemory = VK_NULL_HANDLE;
    VkImage image = VK_NULL_HANDLE;
    VkDeviceMemory imageMemory = VK_NULL_HANDLE;
    VkCommandPool pool = VK_NULL_HANDLE;
    VkCommandBuffer command = VK_NULL_HANDLE;
    VkQueue queue = VK_NULL_HANDLE;
    VkPhysicalDevice physical = VK_NULL_HANDLE;
    VkFence fence = VK_NULL_HANDLE;
    VkResult result = VK_SUCCESS;
    std::string failure;

    auto cleanup = [&]() {
        if (device != VK_NULL_HANDLE) vkDeviceWaitIdle(device);
        if (fence != VK_NULL_HANDLE) vkDestroyFence(device, fence, nullptr);
        if (pool != VK_NULL_HANDLE) vkDestroyCommandPool(device, pool, nullptr);
        if (image != VK_NULL_HANDLE) vkDestroyImage(device, image, nullptr);
        if (imageMemory != VK_NULL_HANDLE) vkFreeMemory(device, imageMemory, nullptr);
        if (staging != VK_NULL_HANDLE) vkDestroyBuffer(device, staging, nullptr);
        if (stagingMemory != VK_NULL_HANDLE) vkFreeMemory(device, stagingMemory, nullptr);
        if (device != VK_NULL_HANDLE) vkDestroyDevice(device, nullptr);
        if (instance != VK_NULL_HANDLE) vkDestroyInstance(instance, nullptr);
    };

    VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};
    app.pApplicationName = "Mali RGBA Upload Readback Test";
    app.applicationVersion = 1;
    app.pEngineName = "Native Five Diagnostic";
    app.engineVersion = 1;
    app.apiVersion = VK_API_VERSION_1_1;
    VkInstanceCreateInfo ici{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};
    ici.pApplicationInfo = &app;
    result = vkCreateInstance(&ici, nullptr, &instance);
    if (result != VK_SUCCESS) failure = "vkCreateInstance: " + resultName(result);

    uint32_t physicalCount = 0;
    if (failure.empty()) {
        result = vkEnumeratePhysicalDevices(instance, &physicalCount, nullptr);
        if (result != VK_SUCCESS || physicalCount == 0)
            failure = "No Vulkan physical device: " + resultName(result);
    }
    if (failure.empty()) {
        std::vector<VkPhysicalDevice> devices(physicalCount);
        result = vkEnumeratePhysicalDevices(instance, &physicalCount, devices.data());
        if (result != VK_SUCCESS) failure = "vkEnumeratePhysicalDevices: " + resultName(result);
        else physical = devices[0];
    }

    uint32_t familyCount = 0;
    std::vector<VkQueueFamilyProperties> families;
    uint32_t queueFamily = UINT32_MAX;
    if (failure.empty()) {
        vkGetPhysicalDeviceQueueFamilyProperties(physical, &familyCount, nullptr);
        families.resize(familyCount);
        vkGetPhysicalDeviceQueueFamilyProperties(physical, &familyCount, families.data());
        for (uint32_t i = 0; i < familyCount; ++i) {
            if (families[i].queueCount > 0 &&
                (families[i].queueFlags & VK_QUEUE_GRAPHICS_BIT) != 0) {
                queueFamily = i;
                break;
            }
        }
        if (queueFamily == UINT32_MAX) failure = "No graphics-capable Vulkan queue family.";
    }

    if (failure.empty()) {
        const float priority = 1.0f;
        VkDeviceQueueCreateInfo qci{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};
        qci.queueFamilyIndex = queueFamily;
        qci.queueCount = 1;
        qci.pQueuePriorities = &priority;
        VkDeviceCreateInfo dci{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};
        dci.queueCreateInfoCount = 1;
        dci.pQueueCreateInfos = &qci;
        result = vkCreateDevice(physical, &dci, nullptr, &device);
        if (result != VK_SUCCESS) failure = "vkCreateDevice: " + resultName(result);
        else vkGetDeviceQueue(device, queueFamily, 0, &queue);
    }

    constexpr uint32_t imageWidth = 8, imageHeight = 8;
    constexpr uint32_t width = 4, height = 4;
    constexpr uint32_t mipLevel = 1, arrayLayer = 1;
    constexpr uint32_t bufferRowLength = 6, bufferImageHeight = 4;
    constexpr VkDeviceSize uploadOffset = 16, readbackOffset = 128;
    constexpr VkDeviceSize rowPitch = bufferRowLength * 4;
    constexpr VkDeviceSize bytes = readbackOffset + rowPitch * bufferImageHeight;
    std::array<uint8_t, width * height * 4> expected{};
    std::array<uint8_t, width * height * 4> actual{};
    for (uint32_t y = 0; y < height; ++y) {
        for (uint32_t x = 0; x < width; ++x) {
            size_t p = (y * width + x) * 4;
            expected[p + 0] = static_cast<uint8_t>(x * 29 + y * 3);
            expected[p + 1] = static_cast<uint8_t>(y * 31 + x * 5);
            expected[p + 2] = static_cast<uint8_t>((x ^ y) * 37);
            expected[p + 3] = 255;
        }
    }

    if (failure.empty()) {
        VkFormatProperties fp{};
        vkGetPhysicalDeviceFormatProperties(physical, VK_FORMAT_R8G8B8A8_UNORM, &fp);
        const VkFormatFeatureFlags need =
            VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT |
            VK_FORMAT_FEATURE_TRANSFER_SRC_BIT |
            VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
        if ((fp.optimalTilingFeatures & need) != need)
            failure = "RGBA8 optimal tiling lacks sampled/transfer source/transfer destination support.";
    }

    if (failure.empty()) {
        VkBufferCreateInfo bci{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};
        bci.size = bytes;
        bci.usage = VK_BUFFER_USAGE_TRANSFER_SRC_BIT | VK_BUFFER_USAGE_TRANSFER_DST_BIT;
        bci.sharingMode = VK_SHARING_MODE_EXCLUSIVE;
        result = vkCreateBuffer(device, &bci, nullptr, &staging);
        if (result != VK_SUCCESS) failure = "vkCreateBuffer: " + resultName(result);
    }
    if (failure.empty()) {
        VkMemoryRequirements req{};
        vkGetBufferMemoryRequirements(device, staging, &req);
        uint32_t type = 0;
        if (!memoryType(physical, req.memoryTypeBits,
                        VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT |
                        VK_MEMORY_PROPERTY_HOST_COHERENT_BIT, &type)) {
            failure = "No HOST_VISIBLE|HOST_COHERENT memory type for staging buffer.";
        } else {
            VkMemoryAllocateInfo mai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};
            mai.allocationSize = req.size;
            mai.memoryTypeIndex = type;
            result = vkAllocateMemory(device, &mai, nullptr, &stagingMemory);
            if (result != VK_SUCCESS) failure = "vkAllocateMemory(staging): " + resultName(result);
            else {
                result = vkBindBufferMemory(device, staging, stagingMemory, 0);
                if (result != VK_SUCCESS) failure = "vkBindBufferMemory: " + resultName(result);
            }
        }
    }
    if (failure.empty()) {
        void* mapped = nullptr;
        result = vkMapMemory(device, stagingMemory, 0, bytes, 0, &mapped);
        if (result != VK_SUCCESS) failure = "vkMapMemory(upload): " + resultName(result);
        else {
            std::memset(mapped, 0xCD, bytes);
            for (uint32_t y = 0; y < height; ++y) {
                std::memcpy(static_cast<uint8_t*>(mapped) + uploadOffset + y * rowPitch,
                            expected.data() + y * width * 4, width * 4);
            }
            vkUnmapMemory(device, stagingMemory);
        }
    }

    if (failure.empty()) {
        VkImageCreateInfo ici2{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};
        ici2.imageType = VK_IMAGE_TYPE_2D;
        ici2.format = VK_FORMAT_R8G8B8A8_UNORM;
        ici2.extent = {imageWidth, imageHeight, 1};
        ici2.mipLevels = 2;
        ici2.arrayLayers = 2;
        ici2.samples = VK_SAMPLE_COUNT_1_BIT;
        ici2.tiling = VK_IMAGE_TILING_OPTIMAL;
        ici2.usage = VK_IMAGE_USAGE_TRANSFER_DST_BIT |
                     VK_IMAGE_USAGE_TRANSFER_SRC_BIT |
                     VK_IMAGE_USAGE_SAMPLED_BIT;
        ici2.sharingMode = VK_SHARING_MODE_EXCLUSIVE;
        ici2.initialLayout = VK_IMAGE_LAYOUT_UNDEFINED;
        result = vkCreateImage(device, &ici2, nullptr, &image);
        if (result != VK_SUCCESS) failure = "vkCreateImage(RGBA8): " + resultName(result);
    }
    if (failure.empty()) {
        VkMemoryRequirements req{};
        vkGetImageMemoryRequirements(device, image, &req);
        uint32_t type = 0;
        if (!memoryType(physical, req.memoryTypeBits, VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT, &type) &&
            !memoryType(physical, req.memoryTypeBits, 0, &type)) {
            failure = "No compatible Vulkan image memory type.";
        } else {
            VkMemoryAllocateInfo mai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};
            mai.allocationSize = req.size;
            mai.memoryTypeIndex = type;
            result = vkAllocateMemory(device, &mai, nullptr, &imageMemory);
            if (result != VK_SUCCESS) failure = "vkAllocateMemory(image): " + resultName(result);
            else {
                result = vkBindImageMemory(device, image, imageMemory, 0);
                if (result != VK_SUCCESS) failure = "vkBindImageMemory: " + resultName(result);
            }
        }
    }
    if (failure.empty()) {
        VkCommandPoolCreateInfo pci{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};
        pci.queueFamilyIndex = queueFamily;
        pci.flags = VK_COMMAND_POOL_CREATE_TRANSIENT_BIT;
        result = vkCreateCommandPool(device, &pci, nullptr, &pool);
        if (result != VK_SUCCESS) failure = "vkCreateCommandPool: " + resultName(result);
    }
    if (failure.empty()) {
        VkCommandBufferAllocateInfo cai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};
        cai.commandPool = pool;
        cai.level = VK_COMMAND_BUFFER_LEVEL_PRIMARY;
        cai.commandBufferCount = 1;
        result = vkAllocateCommandBuffers(device, &cai, &command);
        if (result != VK_SUCCESS) failure = "vkAllocateCommandBuffers: " + resultName(result);
    }
    if (failure.empty()) {
        VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
        begin.flags = VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT;
        result = vkBeginCommandBuffer(command, &begin);
        if (result != VK_SUCCESS) failure = "vkBeginCommandBuffer: " + resultName(result);
    }
    if (failure.empty()) {
        VkImageMemoryBarrier toDst{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};
        toDst.srcAccessMask = 0;
        toDst.dstAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT;
        toDst.oldLayout = VK_IMAGE_LAYOUT_UNDEFINED;
        toDst.newLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
        toDst.srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
        toDst.dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
        toDst.image = image;
        toDst.subresourceRange = {VK_IMAGE_ASPECT_COLOR_BIT, mipLevel, 1, arrayLayer, 1};
        vkCmdPipelineBarrier(command, VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,
            VK_PIPELINE_STAGE_TRANSFER_BIT, 0, 0, nullptr, 0, nullptr, 1, &toDst);

        VkBufferImageCopy upload{};
        upload.bufferOffset = uploadOffset;
        upload.bufferRowLength = bufferRowLength;
        upload.bufferImageHeight = bufferImageHeight;
        upload.imageSubresource = {VK_IMAGE_ASPECT_COLOR_BIT, mipLevel, arrayLayer, 1};
        upload.imageExtent = {width, height, 1};
        vkCmdCopyBufferToImage(command, staging, image,
            VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, 1, &upload);

        VkImageMemoryBarrier toSrc{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};
        toSrc.srcAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT;
        toSrc.dstAccessMask = VK_ACCESS_TRANSFER_READ_BIT;
        toSrc.oldLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
        toSrc.newLayout = VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
        toSrc.srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
        toSrc.dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
        toSrc.image = image;
        toSrc.subresourceRange = {VK_IMAGE_ASPECT_COLOR_BIT, mipLevel, 1, arrayLayer, 1};
        vkCmdPipelineBarrier(command, VK_PIPELINE_STAGE_TRANSFER_BIT,
            VK_PIPELINE_STAGE_TRANSFER_BIT, 0, 0, nullptr, 0, nullptr, 1, &toSrc);

        VkBufferImageCopy download{};
        download.bufferOffset = readbackOffset;
        download.bufferRowLength = bufferRowLength;
        download.bufferImageHeight = bufferImageHeight;
        download.imageSubresource = {VK_IMAGE_ASPECT_COLOR_BIT, mipLevel, arrayLayer, 1};
        download.imageExtent = {width, height, 1};
        vkCmdCopyImageToBuffer(command, image, VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
            staging, 1, &download);
        result = vkEndCommandBuffer(command);
        if (result != VK_SUCCESS) failure = "vkEndCommandBuffer: " + resultName(result);
    }
    if (failure.empty()) {
        VkFenceCreateInfo fci{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
        result = vkCreateFence(device, &fci, nullptr, &fence);
        if (result != VK_SUCCESS) failure = "vkCreateFence: " + resultName(result);
    }
    if (failure.empty()) {
        VkSubmitInfo submit{VK_STRUCTURE_TYPE_SUBMIT_INFO};
        submit.commandBufferCount = 1;
        submit.pCommandBuffers = &command;
        result = vkQueueSubmit(queue, 1, &submit, fence);
        if (result != VK_SUCCESS) failure = "vkQueueSubmit: " + resultName(result);
    }
    if (failure.empty()) {
        result = vkWaitForFences(device, 1, &fence, VK_TRUE, 30'000'000'000ULL);
        if (result != VK_SUCCESS) failure = "vkWaitForFences: " + resultName(result);
    }
    if (failure.empty()) {
        void* mapped = nullptr;
        result = vkMapMemory(device, stagingMemory, 0, bytes, 0, &mapped);
        if (result != VK_SUCCESS) failure = "vkMapMemory(readback): " + resultName(result);
        else {
            for (uint32_t y = 0; y < height; ++y) {
                std::memcpy(actual.data() + y * width * 4,
                            static_cast<uint8_t*>(mapped) + readbackOffset + y * rowPitch,
                            width * 4);
            }
            vkUnmapMemory(device, stagingMemory);
        }
    }

    if (failure.empty()) {
        size_t mismatches = 0;
        size_t first = expected.size();
        for (size_t i = 0; i < expected.size(); ++i) {
            if (expected[i] != actual[i]) {
                if (first == expected.size()) first = i;
                ++mismatches;
            }
        }
        out << "Image: 8x8, selected mip 1 (4x4), array layer 1\n";
        out << "Footprint: upload offset 16, readback offset 128, row length 6 texels (4 padding bytes/row)\n";
        out << "Operations: placed-footprint staging upload -> optimal VkImage -> placed-footprint readback\n";
        out << "Byte comparisons: " << expected.size() << "\n";
        out << "Mismatched bytes: " << mismatches << "\n";
        if (mismatches == 0) out << "VULKAN RGBA FOOTPRINT UPLOAD/READBACK PASSED\n";
        else out << "VULKAN RGBA FOOTPRINT UPLOAD/READBACK FAILED; first mismatch byte "
                 << first << ", expected " << static_cast<int>(expected[first])
                 << ", got " << static_cast<int>(actual[first]) << "\n";
    } else {
        out << "VULKAN RGBA FOOTPRINT UPLOAD/READBACK NOT COMPLETED\n";
        out << failure << "\n";
    }

    cleanup();
    const std::string report = out.str();
    return env->NewStringUTF(report.c_str());
}
