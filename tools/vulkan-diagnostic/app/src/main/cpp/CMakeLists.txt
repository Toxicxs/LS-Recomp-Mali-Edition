cmake_minimum_required(VERSION 3.22.1)
project(vulkan_probe LANGUAGES CXX)

add_library(vulkan_probe SHARED
    vulkan_probe.cpp
    vulkan_texture_probe.cpp
    vulkan_shader_sampling_probe.cpp
    vulkan_bc_upload_probe.cpp
    vulkan_bc_native_formats_probe.cpp
    bc_decoder_vectors.cpp
)

find_library(vulkan-lib vulkan)
find_library(log-lib log)

target_link_libraries(vulkan_probe PRIVATE ${vulkan-lib} ${log-lib})
