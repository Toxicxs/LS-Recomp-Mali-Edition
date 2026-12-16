# ReXGlue v0.15.0 memexport integration audit

Date: 2026-12-16

## Decision

Do **not** replace the Android project's pinned ReXGlue v0.10.0 SDK with v0.15.0 as a drop-in update, and do not remove the Mali per-draw vertex-memexport guard.

The v0.15.0 release is a useful upstream reference, but the source audit did not find a complete Vulkan compute-host path for vertex memory exports. A version bump alone therefore does not establish compatibility with the Mali-G57 limitation.

## Revisions audited

- Android project SDK pin: `f5337cdc947ff6d4c4196737e2c807a48f2a1fc2` (v0.10.0).
- Latest upstream release inspected: `0a5135fadf3befbf7782a7417cef68c730c5b443` (v0.15.0).
- Upstream repository: https://github.com/rexglue/rexglue-sdk

## Source layout changes

The v0.10.0 files used by the Android integration include:

- `src/graphics/primitive_processor.cpp`
- `src/graphics/vulkan/command_processor.cpp`
- `src/graphics/pipeline/shader/spirv_translator.cpp`

In v0.15.0, the corresponding code has moved under `src/gpu/xenos/`, including:

- `src/gpu/xenos/primitive_processor.cpp`
- `src/gpu/xenos/vulkan/primitive_processor.cpp`
- `src/gpu/xenos/vulkan/command_processor.cpp`
- `src/gpu/xenos/pipeline/shader/spirv_translator.cpp`
- `src/gpu/xenos/pipeline/shader/spirv_translator_memexport.cpp`

This is a substantial source/API reorganization. Existing Android patch files target the old source layout and must not be assumed to apply cleanly.

## Memexport findings

At the v0.10.0 pin:

- SPIR-V translation contains `kMemExportCompute` / GL compute execution-model scaffolding.
- The primitive scheduler does not select that host shader mode.
- The Vulkan command processor has no `vkCmdDispatch` call for this path.
- The vertex-memexport draw guard remains fail-fast when `vertexPipelineStoresAndAtomics` is unavailable.

At upstream v0.15.0:

- The SPIR-V translator still contains `kMemExportCompute` translation logic.
- `SetupContext` conditionally adds `VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT` and `VK_SHADER_STAGE_COMPUTE_BIT` to guest stage masks when `vertexPipelineStoresAndAtomics` is unavailable. This is real preparatory support, not an end-to-end memexport fallback.
- The Vulkan command processor still contains a hard `vertexPipelineStoresAndAtomics` capability check during setup and a per-draw fail-fast guard for vertex memexports.
- The command processor contains `CmdVkDispatch` calls for unrelated post-processing/resolve compute workloads, but the audited vertex memexport draw path does not route to a compute pipeline or dispatch it.
- The new dedicated `spirv_translator_memexport.cpp` file is translation code; its existence alone does not prove a host compute pipeline is scheduled, dispatched, synchronized, and joined to rasterization.

These checks do not prove that no indirect or differently named compute mechanism exists anywhere in v0.15.0. They establish that compute-stage visibility and generic dispatch infrastructure exist, while the vertex memexport path remains blocked by explicit setup/draw guards and no demonstrated route from a memexport draw to a compute pipeline. A full call-graph and runtime audit is still required before porting.

## Required implementation before removing the guard

1. Define when a guest vertex shader with memory exports is routed to a compute-host pipeline.
2. Generate/cache a compute pipeline with the correct translated shader and descriptor layout.
3. Derive the guest vertex count and index addressing for indexed and non-indexed draws.
4. Dispatch with bounded workgroups and correct handling of partial final groups.
5. Preserve all guest memory writes, atomics, and ordering semantics.
6. Insert Vulkan memory dependencies from compute writes to every consumer (including vertex/index fetch and later guest memory reads).
7. Schedule the normal graphics pass only after the compute export pass is complete.
8. Preserve query, predication, barriers, resource lifetime, and command-buffer behavior.
9. Add deterministic host tests and a device test on Mali-G57 that verifies exported bytes and rendered output.
10. Only then replace the fail-fast guard with the fully integrated path.

## Android compatibility gate for any future ReXGlue upgrade

Before changing the pin, compare and port all local patches against the new source tree, especially:

- Android build/toolchain changes;
- BC1–BC5 decode fallback;
- Vulkan feature initialization fallback;
- clip/cull-distance fallback;
- descriptor, pipeline-cache, and synchronization changes.

Run patch-application checks and focused source tests first. Do not launch the full APK workflow until these checks pass and the active migration build is no longer running.

## Current status

- Startup fallback for the Mali-G57 remains a separate, merged change.
- The vertex memory-export limitation remains **open**.
- ReXGlue v0.15.0 is **not approved as a drop-in replacement** based on this audit.
- The fail-fast draw guard must remain until a complete alternative is implemented and validated.
