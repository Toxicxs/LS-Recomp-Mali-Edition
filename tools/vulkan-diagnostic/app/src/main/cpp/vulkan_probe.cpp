#include <jni.h>
#include <vulkan/vulkan.h>

#include <algorithm>
#include <cstdint>
#include <iomanip>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

namespace {

std::string versionString(uint32_t version) {
    std::ostringstream out;
    out << VK_VERSION_MAJOR(version) << "."
        << VK_VERSION_MINOR(version) << "."
        << VK_VERSION_PATCH(version);
    return out.str();
}

std::string deviceTypeString(VkPhysicalDeviceType type) {
    switch (type) {
        case VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU: return "Integrated GPU";
        case VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU: return "Discrete GPU";
        case VK_PHYSICAL_DEVICE_TYPE_VIRTUAL_GPU: return "Virtual GPU";
        case VK_PHYSICAL_DEVICE_TYPE_CPU: return "CPU";
        default: return "Other / unknown";
    }
}

bool hasExtension(const std::vector<VkExtensionProperties>& extensions,
                  const char* name) {
    return std::any_of(extensions.begin(), extensions.end(),
        [name](const VkExtensionProperties& item) {
            return std::string(item.extensionName) == name;
        });
}

std::string yesNo(VkBool32 value) {
    return value == VK_TRUE ? "YES" : "NO";
}

std::string sampleCounts(VkSampleCountFlags flags) {
    std::ostringstream out;
    bool first = true;
    const VkSampleCountFlagBits values[] = {
        VK_SAMPLE_COUNT_1_BIT, VK_SAMPLE_COUNT_2_BIT, VK_SAMPLE_COUNT_4_BIT,
        VK_SAMPLE_COUNT_8_BIT, VK_SAMPLE_COUNT_16_BIT, VK_SAMPLE_COUNT_32_BIT,
        VK_SAMPLE_COUNT_64_BIT
    };
    for (VkSampleCountFlagBits value : values) {
        if ((flags & value) != 0) {
            if (!first) out << ", ";
            out << static_cast<uint32_t>(value) << "x";
            first = false;
        }
    }
    return first ? "none" : out.str();
}

bool formatSampled(VkPhysicalDevice device, VkFormat format) {
    VkFormatProperties props{};
    vkGetPhysicalDeviceFormatProperties(device, format, &props);
    return (props.optimalTilingFeatures & VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT) != 0;
}

std::string formatCapabilities(VkPhysicalDevice device, VkFormat format) {
    VkFormatProperties props{};
    vkGetPhysicalDeviceFormatProperties(device, format, &props);
    const VkFormatFeatureFlags flags = props.optimalTilingFeatures;
    std::ostringstream out;
    out << "sampled=" << ((flags & VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT) ? "YES" : "NO")
        << ", linear=" << ((flags & VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT) ? "YES" : "NO")
        << ", transfer-dst=" << ((flags & VK_FORMAT_FEATURE_TRANSFER_DST_BIT) ? "YES" : "NO");
    return out.str();
}

std::string collect() {
    std::ostringstream out;
    out << "MALI VULKAN DIAGNOSTIC\n";
    out << "Report version: 2\n";
    out << "This report contains device capabilities only; no game data is accessed.\n\n";

    VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};
    app.pApplicationName = "Mali Vulkan Diagnostic";
    app.applicationVersion = 1;
    app.pEngineName = "Native Five Diagnostic";
    app.engineVersion = 1;
    app.apiVersion = VK_API_VERSION_1_1;

    VkInstanceCreateInfo createInfo{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};
    createInfo.pApplicationInfo = &app;

    VkInstance instance = VK_NULL_HANDLE;
    VkResult result = vkCreateInstance(&createInfo, nullptr, &instance);
    if (result != VK_SUCCESS) {
        out << "Vulkan instance creation failed: VkResult " << result << "\n";
        out << "The device may not expose a usable Vulkan 1.1 loader.\n";
        return out.str();
    }

    uint32_t count = 0;
    result = vkEnumeratePhysicalDevices(instance, &count, nullptr);
    if (result != VK_SUCCESS || count == 0) {
        out << "No Vulkan physical device found. VkResult " << result << "\n";
        vkDestroyInstance(instance, nullptr);
        return out.str();
    }

    std::vector<VkPhysicalDevice> devices(count);
    result = vkEnumeratePhysicalDevices(instance, &count, devices.data());
    if (result != VK_SUCCESS) {
        out << "Physical device enumeration failed: VkResult " << result << "\n";
        vkDestroyInstance(instance, nullptr);
        return out.str();
    }

    out << "Physical devices found: " << count << "\n\n";

    // Resolve Vulkan 1.1 feature-query entry points dynamically. Android's
    // Vulkan loader does not expose this as a directly linkable symbol.
    PFN_vkGetPhysicalDeviceFeatures2 getFeatures2 =
        reinterpret_cast<PFN_vkGetPhysicalDeviceFeatures2>(
            vkGetInstanceProcAddr(instance, "vkGetPhysicalDeviceFeatures2"));
    if (getFeatures2 == nullptr) {
        getFeatures2 = reinterpret_cast<PFN_vkGetPhysicalDeviceFeatures2>(
            vkGetInstanceProcAddr(instance, "vkGetPhysicalDeviceFeatures2KHR"));
    }

    for (uint32_t index = 0; index < count; ++index) {
        VkPhysicalDevice device = devices[index];

        uint32_t extCount = 0;
        vkEnumerateDeviceExtensionProperties(device, nullptr, &extCount, nullptr);
        std::vector<VkExtensionProperties> extensions(extCount);
        if (extCount > 0) {
            vkEnumerateDeviceExtensionProperties(device, nullptr, &extCount,
                                                  extensions.data());
        }

        VkPhysicalDeviceProperties properties{};
        vkGetPhysicalDeviceProperties(device, &properties);

        VkPhysicalDeviceFeatures2 features{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2};
        VkPhysicalDeviceVulkan12Features features12{
            VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES};
        VkPhysicalDeviceBufferDeviceAddressFeatures bda{
            VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_BUFFER_DEVICE_ADDRESS_FEATURES};
        VkPhysicalDeviceDescriptorIndexingFeatures descriptorIndexing{
            VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DESCRIPTOR_INDEXING_FEATURES};

        bool api12 = properties.apiVersion >= VK_API_VERSION_1_2;
        if (api12) {
            features.pNext = &features12;
        } else {
            void* chain = nullptr;
            if (hasExtension(extensions, VK_KHR_BUFFER_DEVICE_ADDRESS_EXTENSION_NAME)) {
                bda.pNext = chain;
                chain = &bda;
            }
            if (hasExtension(extensions, VK_EXT_DESCRIPTOR_INDEXING_EXTENSION_NAME)) {
                descriptorIndexing.pNext = chain;
                chain = &descriptorIndexing;
            }
            features.pNext = chain;
        }
        if (getFeatures2 != nullptr) {
            getFeatures2(device, &features);
        } else {
            // Keep the base Vulkan 1.0 feature report usable on older loaders.
            vkGetPhysicalDeviceFeatures(device, &features.features);
        }

        out << "DEVICE " << (index + 1) << "\n";
        out << "Name: " << properties.deviceName << "\n";
        out << "Type: " << deviceTypeString(properties.deviceType) << "\n";
        out << "Vendor ID: 0x" << std::hex << properties.vendorID
            << "  Device ID: 0x" << properties.deviceID << std::dec << "\n";
        out << "Vulkan API: " << versionString(properties.apiVersion) << "\n";
        out << "Driver version: " << properties.driverVersion << "\n";
        out << "Max 2D image dimension: " << properties.limits.maxImageDimension2D << "\n";
        out << "Uniform buffer range: " << properties.limits.maxUniformBufferRange << "\n";
        out << "Storage buffer range: " << properties.limits.maxStorageBufferRange << "\n";

        bool bufferAddress = api12
            ? features12.bufferDeviceAddress == VK_TRUE
            : bda.bufferDeviceAddress == VK_TRUE;
        // Vulkan exposes descriptor-indexing as a group of individual features,
        // not as one aggregate descriptorIndexing boolean.
        bool descriptorIndex = api12
            ? (features12.runtimeDescriptorArray == VK_TRUE &&
               features12.shaderSampledImageArrayNonUniformIndexing == VK_TRUE &&
               features12.descriptorBindingPartiallyBound == VK_TRUE)
            : (descriptorIndexing.runtimeDescriptorArray == VK_TRUE &&
               descriptorIndexing.shaderSampledImageArrayNonUniformIndexing == VK_TRUE &&
               descriptorIndexing.descriptorBindingPartiallyBound == VK_TRUE);

        out << "\nRequired feature checks\n";
        out << "bufferDeviceAddress: " << yesNo(bufferAddress) << "\n";
        out << "descriptorIndexing: " << yesNo(descriptorIndex) << "\n";
        out << "shaderInt64: " << yesNo(features.features.shaderInt64) << "\n";
        out << "textureCompressionBC: " << yesNo(features.features.textureCompressionBC) << "\n";
        out << "textureCompressionASTC_LDR: "
            << yesNo(features.features.textureCompressionASTC_LDR) << "\n";
        out << "textureCompressionETC2: " << yesNo(features.features.textureCompressionETC2) << "\n";
        out << "clipDistance: " << yesNo(features.features.shaderClipDistance) << "\n";
        out << "vertexPipelineStoresAndAtomics: "
            << yesNo(features.features.vertexPipelineStoresAndAtomics) << "\n";

        out << "\nSample counts\n";
        out << "Color: " << sampleCounts(properties.limits.framebufferColorSampleCounts) << "\n";
        out << "Depth: " << sampleCounts(properties.limits.framebufferDepthSampleCounts) << "\n";

        out << "\nTexture format sampling\n";
        out << "BC1: " << yesNo(formatSampled(device, VK_FORMAT_BC1_RGBA_UNORM_BLOCK)) << "\n";
        out << "BC3: " << yesNo(formatSampled(device, VK_FORMAT_BC3_UNORM_BLOCK)) << "\n";
        out << "BC7: " << yesNo(formatSampled(device, VK_FORMAT_BC7_UNORM_BLOCK)) << "\n";
        out << "ASTC 4x4: " << yesNo(formatSampled(device, VK_FORMAT_ASTC_4x4_UNORM_BLOCK)) << "\n";

        out << "\nProduction renderer host-format capabilities (optimal tiling)\n";
        const std::pair<const char*, VkFormat> hostFormats[] = {
            {"R8_UNORM", VK_FORMAT_R8_UNORM},
            {"R8G8_UNORM", VK_FORMAT_R8G8_UNORM},
            {"R8G8B8A8_UNORM", VK_FORMAT_R8G8B8A8_UNORM},
            {"R16_UNORM", VK_FORMAT_R16_UNORM},
            {"R16G16_UNORM", VK_FORMAT_R16G16_UNORM},
            {"R16G16B16A16_UNORM", VK_FORMAT_R16G16B16A16_UNORM},
            {"R16G16B16A16_SNORM", VK_FORMAT_R16G16B16A16_SNORM},
            {"R16_SFLOAT", VK_FORMAT_R16_SFLOAT},
            {"R16G16_SFLOAT", VK_FORMAT_R16G16_SFLOAT},
            {"R16G16B16A16_SFLOAT", VK_FORMAT_R16G16B16A16_SFLOAT},
            {"R32_SFLOAT", VK_FORMAT_R32_SFLOAT},
            {"R32G32_SFLOAT", VK_FORMAT_R32G32_SFLOAT},
            {"R32G32B32A32_SFLOAT", VK_FORMAT_R32G32B32A32_SFLOAT}
        };
        for (const auto& item : hostFormats) {
            out << item.first << ": " << formatCapabilities(device, item.second) << "\n";
        }

        out << "\nRelevant extensions\n";
        const char* relevant[] = {
            VK_KHR_BUFFER_DEVICE_ADDRESS_EXTENSION_NAME,
            VK_EXT_DESCRIPTOR_INDEXING_EXTENSION_NAME,
            VK_KHR_SHADER_FLOAT16_INT8_EXTENSION_NAME,
            VK_KHR_16BIT_STORAGE_EXTENSION_NAME
        };
        for (const char* name : relevant) {
            out << name << ": "
                << (hasExtension(extensions, name) ? "present" : "not listed") << "\n";
        }
        out << "Total device extensions: " << extensions.size() << "\n\n";
    }

    vkDestroyInstance(instance, nullptr);
    return out.str();
}

} // namespace

extern "C" JNIEXPORT jstring JNICALL
Java_org_nativefive_vulkandiagnostic_VulkanProbe_collectNative(
        JNIEnv* env, jclass) {
    const std::string report = collect();
    return env->NewStringUTF(report.c_str());
}
