#!/usr/bin/env python3
"""Regression guards for the pinned ReXGlue Mali Vulkan fallback."""
from pathlib import Path
import sys

if len(sys.argv) != 4:
    raise SystemExit("usage: test-android-mali-vulkan-fallback.py vulkan_device.cpp command_processor.cpp pipeline_cache.cpp")

device, processor, pipeline = (Path(p).read_text(encoding="utf-8") for p in sys.argv[1:])

def require(label: str, condition: bool) -> None:
    if not condition:
        raise SystemExit(f"FAIL {label}")
    print(f"PASS {label}")

require("Android default does not require vertexPipelineStoresAndAtomics",
        "vulkan_require_vertex_pipeline_stores_and_atomics, !REX_PLATFORM_ANDROID" in device)
require("unsupported feature is not fabricated as supported",
        "supported_features.vertexPipelineStoresAndAtomics = VK_TRUE" not in device)
require("device selection can retain Android device with explicit warning",
        "shader memory exports will not be emulated" in device and
        "REXCVAR_GET(vulkan_require_vertex_pipeline_stores_and_atomics)" in device)
require("command processor no longer rejects device solely for absent vertex stores",
        "Vulkan vertexPipelineStoresAndAtomics unsupported: guest vertex shader memory " in processor)
require("command processor still supports strict opt-in requirement",
        "if (REXCVAR_GET(vulkan_require_vertex_pipeline_stores_and_atomics))" in processor)
require("per-draw vertex memory exports remain explicitly unsupported without the feature",
        "Vertex shader memexport draw encountered without" in processor)

# The pinned SDK already contains a capability-based user-clip-plane fallback:
# prefer CullDistance where available; otherwise omit user clip planes rather than
# emitting SPIR-V ClipDistance on a device that does not support it.
require("clip-distance fallback uses CullDistance when available",
        "!device_properties.shaderClipDistance && device_properties.shaderCullDistance" in pipeline)
require("clip-distance fallback omits unsupported user clip planes",
        "!device_properties.shaderClipDistance" in pipeline and
        "user_clip_planes = 0;" in pipeline)
require("pipeline emits ClipDistance only when the selected path needs it",
        "if (clip_distance_count)" in pipeline and
        "builder.addCapability(spv::CapabilityClipDistance);" in pipeline)

print("Pinned ReXGlue Mali Vulkan fallback guards passed.")
