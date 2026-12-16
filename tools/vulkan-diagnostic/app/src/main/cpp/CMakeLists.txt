cmake_minimum_required(VERSION 3.22.1)
project(vulkan_probe LANGUAGES C CXX)

set(PLUME_SOURCE_DIR "${CMAKE_CURRENT_LIST_DIR}/../../../../plume" CACHE PATH "Pinned Plume source tree")
if(NOT EXISTS "${PLUME_SOURCE_DIR}/CMakeLists.txt")
    message(FATAL_ERROR "Pinned Plume source tree not found: ${PLUME_SOURCE_DIR}")
endif()

set(PLUME_BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
add_subdirectory("${PLUME_SOURCE_DIR}" "${CMAKE_CURRENT_BINARY_DIR}/plume")
target_compile_definitions(plume PRIVATE NDEBUG)

# Keep the original diagnostic library independent from Plume. Some Android
# drivers fail while loading optional Vulkan backend dependencies at process
# startup, so the Plume probe is loaded only when the user taps its button.
add_library(vulkan_probe SHARED
    vulkan_probe.cpp
    vulkan_texture_probe.cpp
    vulkan_shader_sampling_probe.cpp
    vulkan_bc_upload_probe.cpp
    vulkan_bc_native_formats_probe.cpp
    bc_decoder_vectors.cpp
)

add_library(plume_probe SHARED
    plume_vulkan_probe.cpp
    bc_decoder_vectors.cpp
)

find_library(vulkan-lib vulkan)
find_library(log-lib log)
find_library(android-lib android)

target_link_libraries(vulkan_probe PRIVATE ${vulkan-lib} ${log-lib} ${android-lib})
target_link_libraries(plume_probe PRIVATE plume ${vulkan-lib} ${log-lib} ${android-lib})
