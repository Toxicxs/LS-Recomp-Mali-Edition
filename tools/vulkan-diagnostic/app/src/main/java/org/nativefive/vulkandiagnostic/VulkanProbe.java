package org.nativefive.vulkandiagnostic;

final class VulkanProbe {
    static {
        System.loadLibrary("vulkan_probe");
    }

    private VulkanProbe() {}

    static native String collectNative();
}
