#!/usr/bin/env python3
"""Audit the pinned ReXGlue vertex-memexport fallback boundary on Mali GPUs."""
from pathlib import Path
import sys

if len(sys.argv) != 6:
    raise SystemExit(
        "usage: test-android-mali-memexport-gap.py command_processor.cpp "
        "primitive_processor.cpp spirv_translator.cpp spirv_translator.h pipeline_cache.cpp"
    )

command_processor, primitive_processor, translator_cpp, translator_h, pipeline_cache = (
    Path(p).read_text(encoding="utf-8") for p in sys.argv[1:]
)

def require(label: str, condition: bool) -> None:
    if not condition:
        raise SystemExit(f"FAIL {label}")
    print(f"PASS {label}")

require(
    "SPIR-V translator contains a compute-shader execution model for vertex shaders",
    "kMemExportCompute" in translator_h and "ExecutionModelGLCompute" in translator_cpp,
)
require(
    "command processor declares compute stages when vertex stores are unavailable",
    "if (!device_properties.vertexPipelineStoresAndAtomics)" in command_processor
    and "VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT" in command_processor
    and "VK_SHADER_STAGE_COMPUTE_BIT" in command_processor,
)
require(
    "pinned primitive processor does not yet select the memexport-compute host mode",
    "kMemExportCompute" not in primitive_processor,
)
require(
    "pinned Vulkan command processor does not dispatch compute work",
    "vkCmdDispatch" not in command_processor,
)
require(
    "per-draw memexport guard remains fail-fast rather than silently dropping writes",
    "Vertex shader memexport draw encountered without " in command_processor
    and "vertexPipelineStoresAndAtomics support" in command_processor,
)
require(
    "pipeline cache retains the capability-aware clip-distance fallback",
    "!device_properties.shaderClipDistance && device_properties.shaderCullDistance"
    in pipeline_cache,
)

print(
    "KNOWN LIMITATION: compute translation scaffolding exists, but the pinned draw scheduler "
    "does not select or dispatch the memexport-compute path. Do not remove the per-draw guard "
    "until a complete compute/raster integration and device tests exist."
)
