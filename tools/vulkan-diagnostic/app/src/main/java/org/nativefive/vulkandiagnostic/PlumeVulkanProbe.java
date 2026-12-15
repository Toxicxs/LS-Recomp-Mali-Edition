package org.nativefive.vulkandiagnostic;

final class PlumeVulkanProbe {
    private PlumeVulkanProbe() {}

    static {
        System.loadLibrary("plume_probe");
    }

    static native String runNative();
}
