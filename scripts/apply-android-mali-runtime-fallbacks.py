#!/usr/bin/env python3
"""Apply narrow Mali-G57 Vulkan feature fallbacks to the pinned ReXGlue v0.10.0 tree."""
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: apply-android-mali-runtime-fallbacks.py REXGLUE_SDK_ROOT")

root = Path(sys.argv[1])
device = root / "src/ui/vulkan/vulkan_device.cpp"
processor = root / "src/graphics/vulkan/command_processor.cpp"

def replace_once(path: Path, old: str, new: str, label: str) -> None:
    source = path.read_text(encoding="utf-8")
    if new in source:
        print(f"PASS already applied: {label}")
        return
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected exactly one anchor for {label} in {path}; found {count}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")
    print(f"PASS applied: {label}")

replace_once(
    device,
    """REXCVAR_DEFINE_BOOL(vulkan_require_vertex_pipeline_stores_and_atomics, true, "UI/Vulkan",
                    "Deprecated and ignored for parity; vertexPipelineStoresAndAtomics is always "
                    "required for Vulkan GPU emulation")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);""",
    """// Android can initialize without this feature, but guest vertex-shader memory exports
// remain unsupported; individual draws that require them will still fail.
REXCVAR_DEFINE_BOOL(vulkan_require_vertex_pipeline_stores_and_atomics, !REX_PLATFORM_ANDROID,
                    "UI/Vulkan",
                    "Refuse devices without vertexPipelineStoresAndAtomics (guest vertex memory "
                    "exports in GPU emulation)")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);""",
    "Android defaults to not requiring vertexPipelineStoresAndAtomics",
)

replace_once(
    device,
    """    if (!supported_features.vertexPipelineStoresAndAtomics) {
      REXLOG_WARN(
          "Vulkan device '{}' doesn't support vertexPipelineStoresAndAtomics, which "
          "is required for Vulkan GPU emulation parity",
          properties.deviceName);
      return nullptr;
    }""",
    """    if (!supported_features.vertexPipelineStoresAndAtomics) {
      if (REXCVAR_GET(vulkan_require_vertex_pipeline_stores_and_atomics)) {
        REXLOG_WARN(
            "Vulkan device '{}' doesn't support vertexPipelineStoresAndAtomics, which "
            "is required for Vulkan GPU emulation parity",
            properties.deviceName);
        return nullptr;
      }
      REXLOG_WARN(
          "Vulkan device '{}' doesn't support vertexPipelineStoresAndAtomics: guest vertex "
          "shader memory exports will not be emulated",
          properties.deviceName);
    }""",
    "device selection preserves the real unsupported feature bit",
)

replace_once(
    processor,
    """  if (!device_properties.vertexPipelineStoresAndAtomics) {
    REXGPU_ERROR(
        "Vulkan vertexPipelineStoresAndAtomics is required for GPU emulation and "
        "D3D12 parity, but unsupported by the selected device");
    return false;
  }""",
    """  if (!device_properties.vertexPipelineStoresAndAtomics) {
    if (REXCVAR_GET(vulkan_require_vertex_pipeline_stores_and_atomics)) {
      REXGPU_ERROR(
          "Vulkan vertexPipelineStoresAndAtomics is required for GPU emulation and "
          "D3D12 parity, but unsupported by the selected device");
      return false;
    }
    REXGPU_WARN(
        "Vulkan vertexPipelineStoresAndAtomics unsupported: guest vertex shader memory "
        "exports are not emulated");
  }""",
    "command processor can initialize with an explicit warning; guest memexport draws remain unsupported",
)

print("Mali Vulkan runtime fallback patch applied.")
