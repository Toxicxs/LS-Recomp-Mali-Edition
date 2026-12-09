#include <jni.h>
#include <vulkan/vulkan.h>
#include "bc_sampling_spv.h"
#include <array>
#include <cstdint>
#include <cstring>
#include <sstream>
#include <string>
#include <vector>

extern "C" void DecodeBCBlockToRGBA(uint32_t format,const uint8_t* src,uint8_t* rgba);

namespace {
bool findMemory(VkPhysicalDevice p,uint32_t bits,VkMemoryPropertyFlags flags,uint32_t* out){
 VkPhysicalDeviceMemoryProperties m{};vkGetPhysicalDeviceMemoryProperties(p,&m);
 for(uint32_t i=0;i<m.memoryTypeCount;i++)if((bits&(1u<<i))&&(m.memoryTypes[i].propertyFlags&flags)==flags){*out=i;return true;}
 return false;
}
}
extern "C" JNIEXPORT jstring JNICALL
Java_org_nativefive_vulkandiagnostic_VulkanBcUploadProbe_runNative(JNIEnv* env,jclass){
 std::ostringstream log;log<<"BC1-BC5 CPU DECODE -> VULKAN GPU TEXTURE TEST\nFive synthetic 4x4 blocks; no game data is accessed.\n";
 constexpr uint32_t W=20,H=4;constexpr VkDeviceSize bytes=W*H*4,outputBytes=W*H*4*sizeof(uint32_t);
 std::array<uint8_t,bytes> expected{};
 const uint8_t bc1[8]={0x00,0xF8,0xE0,0x07,0,0,0,0};
 const uint8_t bc2[16]={0xAA,0xAA,0xAA,0xAA,0xAA,0xAA,0xAA,0xAA,0x00,0xF8,0xE0,0x07,0,0,0,0};
 const uint8_t bc3[16]={200,100,0,0,0,0,0,0,0x00,0xF8,0xE0,0x07,0,0,0,0};
 const uint8_t bc4[8]={200,100,0,0,0,0,0,0};
 const uint8_t bc5[16]={200,100,0,0,0,0,0,0,50,10,0,0,0,0,0,0};
 const uint8_t* blocks[5]={bc1,bc2,bc3,bc4,bc5};const uint32_t sizes[5]={8,16,16,8,16};
 const char* names[5]={"BC1","BC2","BC3","BC4 grayscale expansion","BC5 RG expansion"};
 for(uint32_t t=0;t<5;t++){uint8_t rgba[64]={};DecodeBCBlockToRGBA(t+1,blocks[t],rgba);for(uint32_t y=0;y<4;y++)std::memcpy(expected.data()+(y*W+t*4)*4,rgba+y*16,16);}
 VkInstance instance=VK_NULL_HANDLE;VkPhysicalDevice physical=VK_NULL_HANDLE;VkDevice device=VK_NULL_HANDLE;VkQueue queue=VK_NULL_HANDLE;uint32_t family=UINT32_MAX;
 VkBuffer upload=VK_NULL_HANDLE,output=VK_NULL_HANDLE;VkDeviceMemory uploadMem=VK_NULL_HANDLE,outputMem=VK_NULL_HANDLE;
 VkImage image=VK_NULL_HANDLE;VkDeviceMemory imageMem=VK_NULL_HANDLE;VkImageView view=VK_NULL_HANDLE;VkSampler sampler=VK_NULL_HANDLE;
 VkDescriptorSetLayout setLayout=VK_NULL_HANDLE;VkDescriptorPool descPool=VK_NULL_HANDLE;VkPipelineLayout pipelineLayout=VK_NULL_HANDLE;
 VkShaderModule shader=VK_NULL_HANDLE;VkPipeline pipeline=VK_NULL_HANDLE;VkCommandPool commandPool=VK_NULL_HANDLE;VkFence fence=VK_NULL_HANDLE;
 std::string error;
 auto check=[&](VkResult r,const char* label){if(r!=VK_SUCCESS&&error.empty())error=std::string(label)+" returned VkResult "+std::to_string((int)r);};
 auto cleanup=[&](){if(device)vkDeviceWaitIdle(device);if(fence)vkDestroyFence(device,fence,nullptr);if(commandPool)vkDestroyCommandPool(device,commandPool,nullptr);
 if(pipeline)vkDestroyPipeline(device,pipeline,nullptr);if(shader)vkDestroyShaderModule(device,shader,nullptr);if(pipelineLayout)vkDestroyPipelineLayout(device,pipelineLayout,nullptr);
 if(descPool)vkDestroyDescriptorPool(device,descPool,nullptr);if(setLayout)vkDestroyDescriptorSetLayout(device,setLayout,nullptr);
 if(view)vkDestroyImageView(device,view,nullptr);if(sampler)vkDestroySampler(device,sampler,nullptr);
 if(image)vkDestroyImage(device,image,nullptr);if(imageMem)vkFreeMemory(device,imageMem,nullptr);
 if(upload)vkDestroyBuffer(device,upload,nullptr);if(uploadMem)vkFreeMemory(device,uploadMem,nullptr);
 if(output)vkDestroyBuffer(device,output,nullptr);if(outputMem)vkFreeMemory(device,outputMem,nullptr);
 if(device)vkDestroyDevice(device,nullptr);if(instance)vkDestroyInstance(instance,nullptr);};
 VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.pApplicationName="BC decoded texture upload probe";app.apiVersion=VK_API_VERSION_1_1;
 VkInstanceCreateInfo ici{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ici.pApplicationInfo=&app;check(vkCreateInstance(&ici,nullptr,&instance),"vkCreateInstance");
 uint32_t count=0;if(error.empty()){check(vkEnumeratePhysicalDevices(instance,&count,nullptr),"enumerate physical devices");if(!count&&error.empty())error="No Vulkan physical device.";}
 if(error.empty()){std::vector<VkPhysicalDevice> devices(count);check(vkEnumeratePhysicalDevices(instance,&count,devices.data()),"enumerate physical devices");if(error.empty())physical=devices[0];}
 if(error.empty()){uint32_t n=0;vkGetPhysicalDeviceQueueFamilyProperties(physical,&n,nullptr);std::vector<VkQueueFamilyProperties> qf(n);vkGetPhysicalDeviceQueueFamilyProperties(physical,&n,qf.data());for(uint32_t i=0;i<n;i++)if(qf[i].queueCount&&(qf[i].queueFlags&VK_QUEUE_COMPUTE_BIT)){family=i;break;}if(family==UINT32_MAX)error="No compute-capable queue family.";}
 if(error.empty()){float priority=1;VkDeviceQueueCreateInfo qi{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qi.queueFamilyIndex=family;qi.queueCount=1;qi.pQueuePriorities=&priority;VkDeviceCreateInfo di{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};di.queueCreateInfoCount=1;di.pQueueCreateInfos=&qi;check(vkCreateDevice(physical,&di,nullptr,&device),"vkCreateDevice");if(error.empty())vkGetDeviceQueue(device,family,0,&queue);}
 auto createBuffer=[&](VkDeviceSize size,VkBufferUsageFlags usage,VkBuffer* buffer,VkDeviceMemory* memory){VkBufferCreateInfo bi{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};bi.size=size;bi.usage=usage;bi.sharingMode=VK_SHARING_MODE_EXCLUSIVE;check(vkCreateBuffer(device,&bi,nullptr,buffer),"vkCreateBuffer");if(!error.empty())return;VkMemoryRequirements mr{};vkGetBufferMemoryRequirements(device,*buffer,&mr);uint32_t mt=0;if(!findMemory(physical,mr.memoryTypeBits,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT,&mt)){error="No HOST_VISIBLE|HOST_COHERENT buffer memory.";return;}VkMemoryAllocateInfo ma{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};ma.allocationSize=mr.size;ma.memoryTypeIndex=mt;check(vkAllocateMemory(device,&ma,nullptr,memory),"allocate buffer memory");if(error.empty())check(vkBindBufferMemory(device,*buffer,*memory,0),"bind buffer memory");};
 if(error.empty())createBuffer(bytes,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,&upload,&uploadMem);
 if(error.empty())createBuffer(outputBytes,VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&output,&outputMem);
 if(error.empty()){void* p=nullptr;check(vkMapMemory(device,uploadMem,0,bytes,0,&p),"map upload buffer");if(error.empty()){std::memcpy(p,expected.data(),bytes);vkUnmapMemory(device,uploadMem);}}
 if(error.empty()){VkFormatProperties fp{};vkGetPhysicalDeviceFormatProperties(physical,VK_FORMAT_R8G8B8A8_UNORM,&fp);VkFormatFeatureFlags need=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;if((fp.optimalTilingFeatures&need)!=need)error="RGBA8 image does not support sampled-image and transfer-destination features.";}
 if(error.empty()){VkImageCreateInfo ii{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};ii.imageType=VK_IMAGE_TYPE_2D;ii.format=VK_FORMAT_R8G8B8A8_UNORM;ii.extent={W,H,1};ii.mipLevels=1;ii.arrayLayers=1;ii.samples=VK_SAMPLE_COUNT_1_BIT;ii.tiling=VK_IMAGE_TILING_OPTIMAL;ii.usage=VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT;ii.sharingMode=VK_SHARING_MODE_EXCLUSIVE;check(vkCreateImage(device,&ii,nullptr,&image),"vkCreateImage");if(error.empty()){VkMemoryRequirements mr{};vkGetImageMemoryRequirements(device,image,&mr);uint32_t mt=0;if(!findMemory(physical,mr.memoryTypeBits,VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT,&mt)&&!findMemory(physical,mr.memoryTypeBits,0,&mt))error="No compatible image memory type.";else{VkMemoryAllocateInfo ma{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};ma.allocationSize=mr.size;ma.memoryTypeIndex=mt;check(vkAllocateMemory(device,&ma,nullptr,&imageMem),"allocate image memory");if(error.empty())check(vkBindImageMemory(device,image,imageMem,0),"bind image memory");}}}
 if(error.empty()){VkImageViewCreateInfo vi{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO};vi.image=image;vi.viewType=VK_IMAGE_VIEW_TYPE_2D;vi.format=VK_FORMAT_R8G8B8A8_UNORM;vi.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};check(vkCreateImageView(device,&vi,nullptr,&view),"vkCreateImageView");}
 if(error.empty()){VkSamplerCreateInfo si{VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO};si.magFilter=si.minFilter=VK_FILTER_NEAREST;si.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST;si.addressModeU=si.addressModeV=si.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;si.maxLod=0;check(vkCreateSampler(device,&si,nullptr,&sampler),"vkCreateSampler");}
 if(error.empty()){VkDescriptorSetLayoutBinding b[2]{};b[0].binding=0;b[0].descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER;b[0].descriptorCount=1;b[0].stageFlags=VK_SHADER_STAGE_COMPUTE_BIT;b[1].binding=1;b[1].descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER;b[1].descriptorCount=1;b[1].stageFlags=VK_SHADER_STAGE_COMPUTE_BIT;VkDescriptorSetLayoutCreateInfo li{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};li.bindingCount=2;li.pBindings=b;check(vkCreateDescriptorSetLayout(device,&li,nullptr,&setLayout),"descriptor set layout");}
 VkDescriptorSet set=VK_NULL_HANDLE;
 if(error.empty()){VkDescriptorPoolSize sizes[2]={{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,1},{VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1}};VkDescriptorPoolCreateInfo pi{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};pi.maxSets=1;pi.poolSizeCount=2;pi.pPoolSizes=sizes;check(vkCreateDescriptorPool(device,&pi,nullptr,&descPool),"descriptor pool");if(error.empty()){VkDescriptorSetAllocateInfo da{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};da.descriptorPool=descPool;da.descriptorSetCount=1;da.pSetLayouts=&setLayout;check(vkAllocateDescriptorSets(device,&da,&set),"allocate descriptor set");}if(error.empty()){VkDescriptorImageInfo im{sampler,view,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};VkDescriptorBufferInfo bu{output,0,outputBytes};VkWriteDescriptorSet wr[2]{};wr[0]={VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET};wr[0].dstSet=set;wr[0].dstBinding=0;wr[0].descriptorCount=1;wr[0].descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER;wr[0].pImageInfo=&im;wr[1]={VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET};wr[1].dstSet=set;wr[1].dstBinding=1;wr[1].descriptorCount=1;wr[1].descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER;wr[1].pBufferInfo=&bu;vkUpdateDescriptorSets(device,2,wr,0,nullptr);}}
 if(error.empty()){VkPipelineLayoutCreateInfo li{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};li.setLayoutCount=1;li.pSetLayouts=&setLayout;check(vkCreatePipelineLayout(device,&li,nullptr,&pipelineLayout),"pipeline layout");}
 if(error.empty()){VkShaderModuleCreateInfo si{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};si.codeSize=sizeof(bc_sampling_spv);si.pCode=bc_sampling_spv;check(vkCreateShaderModule(device,&si,nullptr,&shader),"shader module");}
 if(error.empty()){VkPipelineShaderStageCreateInfo st{VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO};st.stage=VK_SHADER_STAGE_COMPUTE_BIT;st.module=shader;st.pName="main";VkComputePipelineCreateInfo pi{VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO};pi.stage=st;pi.layout=pipelineLayout;check(vkCreateComputePipelines(device,VK_NULL_HANDLE,1,&pi,nullptr,&pipeline),"compute pipeline");}
 if(error.empty()){VkCommandPoolCreateInfo pi{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};pi.queueFamilyIndex=family;check(vkCreateCommandPool(device,&pi,nullptr,&commandPool),"command pool");}
 VkCommandBuffer cmd=VK_NULL_HANDLE;
 if(error.empty()){VkCommandBufferAllocateInfo ca{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};ca.commandPool=commandPool;ca.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;ca.commandBufferCount=1;check(vkAllocateCommandBuffers(device,&ca,&cmd),"command buffer");}
 if(error.empty()){VkCommandBufferBeginInfo bi{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};bi.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT;check(vkBeginCommandBuffer(cmd,&bi),"begin command buffer");if(error.empty()){VkImageMemoryBarrier a{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};a.dstAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;a.oldLayout=VK_IMAGE_LAYOUT_UNDEFINED;a.newLayout=VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;a.srcQueueFamilyIndex=a.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;a.image=image;a.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,0,nullptr,0,nullptr,1,&a);VkBufferImageCopy cp{};cp.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};cp.imageExtent={W,H,1};vkCmdCopyBufferToImage(cmd,upload,image,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,1,&cp);VkImageMemoryBarrier b{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};b.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;b.dstAccessMask=VK_ACCESS_SHADER_READ_BIT;b.oldLayout=VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;b.newLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL;b.srcQueueFamilyIndex=b.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;b.image=image;b.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,0,0,nullptr,0,nullptr,1,&b);vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pipeline);vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pipelineLayout,0,1,&set,0,nullptr);vkCmdDispatch(cmd,3,1,1);VkBufferMemoryBarrier hb{VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER};hb.srcAccessMask=VK_ACCESS_SHADER_WRITE_BIT;hb.dstAccessMask=VK_ACCESS_HOST_READ_BIT;hb.srcQueueFamilyIndex=hb.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;hb.buffer=output;hb.offset=0;hb.size=outputBytes;vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,0,nullptr,1,&hb,0,nullptr);check(vkEndCommandBuffer(cmd),"end command buffer");}}
 if(error.empty()){VkFenceCreateInfo fi{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};check(vkCreateFence(device,&fi,nullptr,&fence),"fence");if(error.empty()){VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO};si.commandBufferCount=1;si.pCommandBuffers=&cmd;check(vkQueueSubmit(queue,1,&si,fence),"queue submit");}if(error.empty())check(vkWaitForFences(device,1,&fence,VK_TRUE,30000000000ULL),"wait fence");}
 if(error.empty()){void* p=nullptr;check(vkMapMemory(device,outputMem,0,outputBytes,0,&p),"map shader output");if(error.empty()){const uint32_t* got=(const uint32_t*)p;size_t mismatches=0,first=bytes;uint32_t firstGot=0;for(size_t i=0;i<bytes;i++)if(got[i]!=expected[i]){if(first==bytes){first=i;firstGot=got[i];}mismatches++;}vkUnmapMemory(device,outputMem);log<<"Decoded formats: BC1, BC2, BC3, BC4, BC5\nCPU conversion: BC4 -> grayscale RGBA; BC5 -> RG plus opaque alpha\nGPU path: RGBA8 image upload -> compute shader texelFetch -> storage buffer readback\nRGBA channel comparisons: "<<bytes<<"\nMismatched channels: "<<mismatches<<"\n";for(uint32_t i=0;i<5;i++)log<<"Tile "<<names[i]<<": 4x4 decoded block\n";if(!mismatches)log<<"BC1-BC5 CPU DECODE -> VULKAN GPU SAMPLING PASSED\n";else log<<"BC1-BC5 CPU DECODE -> VULKAN GPU SAMPLING FAILED; first mismatch "<<first<<" expected "<<(int)expected[first]<<" got "<<firstGot<<"\n";}}
 if(!error.empty())log<<"BC1-BC5 CPU DECODE -> VULKAN GPU SAMPLING NOT COMPLETED\n"<<error<<"\n";
 cleanup();std::string result=log.str();return env->NewStringUTF(result.c_str());
}
