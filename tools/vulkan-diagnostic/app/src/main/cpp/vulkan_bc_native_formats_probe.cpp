#include <jni.h>
#include <vulkan/vulkan.h>
#include "bc_native_formats_spv.h"
#include <array>
#include <cstdint>
#include <cstring>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

extern "C" void DecodeBCBlockToRGBA(uint32_t format,const uint8_t* src,uint8_t* rgba);

namespace {
bool memoryType(VkPhysicalDevice p,uint32_t bits,VkMemoryPropertyFlags flags,uint32_t* out) {
  VkPhysicalDeviceMemoryProperties props{}; vkGetPhysicalDeviceMemoryProperties(p,&props);
  for(uint32_t i=0;i<props.memoryTypeCount;i++)
    if((bits&(1u<<i)) && (props.memoryTypes[i].propertyFlags&flags)==flags) { *out=i; return true; }
  return false;
}
}
extern "C" JNIEXPORT jstring JNICALL
Java_org_nativefive_vulkandiagnostic_VulkanBcNativeFormatsProbe_runNative(JNIEnv* env,jclass) {
  std::ostringstream log;
  log<<"BC4/BC5 PRODUCTION HOST-FORMAT GPU SAMPLING TEST\n"
     <<"Synthetic blocks only; no game data is accessed.\n"
     <<"Production host formats: BC4 -> R8_UNORM; BC5 -> R8G8_UNORM\n";
  const uint8_t bc4[8]={200,100,0,0,0,0,0,0};
  const uint8_t bc5[16]={200,100,0,0,0,0,0,0,50,10,0,0,0,0,0,0};
  std::array<uint8_t,64> rgba4{},rgba5{};
  DecodeBCBlockToRGBA(4,bc4,rgba4.data());
  DecodeBCBlockToRGBA(5,bc5,rgba5.data());
  std::array<uint8_t,64> expected{};
  for(size_t i=0;i<16;i++) {
    expected[i*4+0]=rgba4[i*4+0];
    expected[i*4+1]=rgba5[i*4+0];
    expected[i*4+2]=rgba5[i*4+1];
    expected[i*4+3]=255;
  }

  VkInstance instance=VK_NULL_HANDLE; VkPhysicalDevice physical=VK_NULL_HANDLE;
  VkDevice device=VK_NULL_HANDLE; VkQueue queue=VK_NULL_HANDLE; uint32_t family=UINT32_MAX;
  VkBuffer upload4=VK_NULL_HANDLE,upload5=VK_NULL_HANDLE,output=VK_NULL_HANDLE;
  VkDeviceMemory upload4Mem=VK_NULL_HANDLE,upload5Mem=VK_NULL_HANDLE,outputMem=VK_NULL_HANDLE;
  VkImage image4=VK_NULL_HANDLE,image5=VK_NULL_HANDLE;
  VkDeviceMemory image4Mem=VK_NULL_HANDLE,image5Mem=VK_NULL_HANDLE;
  VkImageView view4=VK_NULL_HANDLE,view5=VK_NULL_HANDLE;
  VkSampler sampler=VK_NULL_HANDLE;
  VkDescriptorSetLayout setLayout=VK_NULL_HANDLE; VkDescriptorPool descPool=VK_NULL_HANDLE;
  VkPipelineLayout pipelineLayout=VK_NULL_HANDLE; VkShaderModule shader=VK_NULL_HANDLE;
  VkPipeline pipeline=VK_NULL_HANDLE; VkCommandPool commandPool=VK_NULL_HANDLE; VkFence fence=VK_NULL_HANDLE;
  std::string error;
  auto check=[&](VkResult r,const char* what){if(r!=VK_SUCCESS&&error.empty()) error=std::string(what)+" VkResult="+std::to_string((int)r);};
  auto cleanup=[&](){
    if(device) vkDeviceWaitIdle(device);
    if(fence) vkDestroyFence(device,fence,nullptr);
    if(commandPool) vkDestroyCommandPool(device,commandPool,nullptr);
    if(pipeline) vkDestroyPipeline(device,pipeline,nullptr);
    if(shader) vkDestroyShaderModule(device,shader,nullptr);
    if(pipelineLayout) vkDestroyPipelineLayout(device,pipelineLayout,nullptr);
    if(descPool) vkDestroyDescriptorPool(device,descPool,nullptr);
    if(setLayout) vkDestroyDescriptorSetLayout(device,setLayout,nullptr);
    if(view4) vkDestroyImageView(device,view4,nullptr);
    if(view5) vkDestroyImageView(device,view5,nullptr);
    if(sampler) vkDestroySampler(device,sampler,nullptr);
    if(image4) vkDestroyImage(device,image4,nullptr);
    if(image5) vkDestroyImage(device,image5,nullptr);
    if(image4Mem) vkFreeMemory(device,image4Mem,nullptr);
    if(image5Mem) vkFreeMemory(device,image5Mem,nullptr);
    if(upload4) vkDestroyBuffer(device,upload4,nullptr);
    if(upload5) vkDestroyBuffer(device,upload5,nullptr);
    if(output) vkDestroyBuffer(device,output,nullptr);
    if(upload4Mem) vkFreeMemory(device,upload4Mem,nullptr);
    if(upload5Mem) vkFreeMemory(device,upload5Mem,nullptr);
    if(outputMem) vkFreeMemory(device,outputMem,nullptr);
    if(device) vkDestroyDevice(device,nullptr);
    if(instance) vkDestroyInstance(instance,nullptr);
  };
  VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO}; app.pApplicationName="BC4 BC5 native format probe"; app.apiVersion=VK_API_VERSION_1_1;
  VkInstanceCreateInfo ici{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO}; ici.pApplicationInfo=&app;
  check(vkCreateInstance(&ici,nullptr,&instance),"vkCreateInstance");
  uint32_t count=0;
  if(error.empty()) { check(vkEnumeratePhysicalDevices(instance,&count,nullptr),"enumerate devices"); if(!count&&error.empty()) error="No Vulkan physical device"; }
  if(error.empty()) { std::vector<VkPhysicalDevice> ds(count); check(vkEnumeratePhysicalDevices(instance,&count,ds.data()),"enumerate devices"); if(error.empty()) physical=ds[0]; }
  if(error.empty()) {
    uint32_t n=0; vkGetPhysicalDeviceQueueFamilyProperties(physical,&n,nullptr);
    std::vector<VkQueueFamilyProperties> q(n); vkGetPhysicalDeviceQueueFamilyProperties(physical,&n,q.data());
    for(uint32_t i=0;i<n;i++) if(q[i].queueCount&&(q[i].queueFlags&VK_QUEUE_COMPUTE_BIT)){family=i;break;}
    if(family==UINT32_MAX) error="No compute queue family";
  }
  if(error.empty()) {
    float priority=1; VkDeviceQueueCreateInfo qi{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};
    qi.queueFamilyIndex=family; qi.queueCount=1; qi.pQueuePriorities=&priority;
    VkDeviceCreateInfo di{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO}; di.queueCreateInfoCount=1; di.pQueueCreateInfos=&qi;
    check(vkCreateDevice(physical,&di,nullptr,&device),"vkCreateDevice");
    if(error.empty()) vkGetDeviceQueue(device,family,0,&queue);
  }
  auto makeBuffer=[&](VkDeviceSize size,VkBufferUsageFlags usage,VkBuffer* b,VkDeviceMemory* m) {
    VkBufferCreateInfo ci{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO}; ci.size=size; ci.usage=usage; ci.sharingMode=VK_SHARING_MODE_EXCLUSIVE;
    check(vkCreateBuffer(device,&ci,nullptr,b),"vkCreateBuffer"); if(!error.empty()) return;
    VkMemoryRequirements req{}; vkGetBufferMemoryRequirements(device,*b,&req); uint32_t mt=0;
    if(!memoryType(physical,req.memoryTypeBits,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT,&mt)){error="No coherent host-visible buffer memory";return;}
    VkMemoryAllocateInfo ai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO}; ai.allocationSize=req.size; ai.memoryTypeIndex=mt;
    check(vkAllocateMemory(device,&ai,nullptr,m),"allocate buffer memory");
    if(error.empty()) check(vkBindBufferMemory(device,*b,*m,0),"bind buffer memory");
  };
  auto makeImage=[&](VkFormat format,VkImage* image,VkDeviceMemory* mem) {
    VkImageCreateInfo ci{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO}; ci.imageType=VK_IMAGE_TYPE_2D; ci.format=format;
    ci.extent={4,4,1}; ci.mipLevels=1; ci.arrayLayers=1; ci.samples=VK_SAMPLE_COUNT_1_BIT;
    ci.tiling=VK_IMAGE_TILING_OPTIMAL; ci.usage=VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT;
    ci.sharingMode=VK_SHARING_MODE_EXCLUSIVE;
    check(vkCreateImage(device,&ci,nullptr,image),"vkCreateImage"); if(!error.empty()) return;
    VkMemoryRequirements req{}; vkGetImageMemoryRequirements(device,*image,&req); uint32_t mt=0;
    if(!memoryType(physical,req.memoryTypeBits,VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT,&mt)&&!memoryType(physical,req.memoryTypeBits,0,&mt)){error="No compatible image memory";return;}
    VkMemoryAllocateInfo ai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO}; ai.allocationSize=req.size; ai.memoryTypeIndex=mt;
    check(vkAllocateMemory(device,&ai,nullptr,mem),"allocate image memory");
    if(error.empty()) check(vkBindImageMemory(device,*image,*mem,0),"bind image memory");
  };
  if(error.empty()) {
    for(auto item: {std::pair<VkFormat,const char*>{VK_FORMAT_R8_UNORM,"R8_UNORM"},{VK_FORMAT_R8G8_UNORM,"R8G8_UNORM"}}) {
      VkFormatProperties fp{}; vkGetPhysicalDeviceFormatProperties(physical,item.first,&fp);
      VkFormatFeatureFlags required=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
      if((fp.optimalTilingFeatures&required)!=required) { error=std::string(item.second)+" lacks sampled-image or transfer-destination support"; break; }
      log<<item.second<<" sampled + transfer-dst: YES\n";
    }
  }
  if(error.empty()) makeBuffer(16,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,&upload4,&upload4Mem);
  if(error.empty()) makeBuffer(32,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,&upload5,&upload5Mem);
  if(error.empty()) makeBuffer(16*4*sizeof(uint32_t),VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&output,&outputMem);
  if(error.empty()) {
    void* p=nullptr; check(vkMapMemory(device,upload4Mem,0,16,0,&p),"map BC4 staging");
    if(error.empty()){for(size_t i=0;i<16;i++) static_cast<uint8_t*>(p)[i]=rgba4[i*4]; vkUnmapMemory(device,upload4Mem);}
  }
  if(error.empty()) {
    void* p=nullptr; check(vkMapMemory(device,upload5Mem,0,32,0,&p),"map BC5 staging");
    if(error.empty()){for(size_t i=0;i<16;i++){static_cast<uint8_t*>(p)[i*2]=rgba5[i*4];static_cast<uint8_t*>(p)[i*2+1]=rgba5[i*4+1];} vkUnmapMemory(device,upload5Mem);}
  }
  if(error.empty()) makeImage(VK_FORMAT_R8_UNORM,&image4,&image4Mem);
  if(error.empty()) makeImage(VK_FORMAT_R8G8_UNORM,&image5,&image5Mem);
  auto makeView=[&](VkImage image,VkFormat format,VkImageView* view) {
    VkImageViewCreateInfo ci{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO}; ci.image=image; ci.viewType=VK_IMAGE_VIEW_TYPE_2D;
    ci.format=format; ci.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
    check(vkCreateImageView(device,&ci,nullptr,view),"vkCreateImageView");
  };
  if(error.empty()) makeView(image4,VK_FORMAT_R8_UNORM,&view4);
  if(error.empty()) makeView(image5,VK_FORMAT_R8G8_UNORM,&view5);
  if(error.empty()) {
    VkSamplerCreateInfo ci{VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO}; ci.magFilter=ci.minFilter=VK_FILTER_NEAREST;
    ci.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST; ci.addressModeU=ci.addressModeV=ci.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE; ci.maxLod=0;
    check(vkCreateSampler(device,&ci,nullptr,&sampler),"vkCreateSampler");
  }
  if(error.empty()) {
    VkDescriptorSetLayoutBinding b[3]{};
    for(uint32_t i=0;i<2;i++){b[i].binding=i;b[i].descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER;b[i].descriptorCount=1;b[i].stageFlags=VK_SHADER_STAGE_COMPUTE_BIT;}
    b[2].binding=2;b[2].descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER;b[2].descriptorCount=1;b[2].stageFlags=VK_SHADER_STAGE_COMPUTE_BIT;
    VkDescriptorSetLayoutCreateInfo ci{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO}; ci.bindingCount=3; ci.pBindings=b;
    check(vkCreateDescriptorSetLayout(device,&ci,nullptr,&setLayout),"descriptor set layout");
  }
  VkDescriptorSet set=VK_NULL_HANDLE;
  if(error.empty()) {
    VkDescriptorPoolSize sizes[2]={{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,2},{VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1}};
    VkDescriptorPoolCreateInfo ci{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO}; ci.maxSets=1; ci.poolSizeCount=2; ci.pPoolSizes=sizes;
    check(vkCreateDescriptorPool(device,&ci,nullptr,&descPool),"descriptor pool");
    if(error.empty()){VkDescriptorSetAllocateInfo ai{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};ai.descriptorPool=descPool;ai.descriptorSetCount=1;ai.pSetLayouts=&setLayout;check(vkAllocateDescriptorSets(device,&ai,&set),"allocate descriptor set");}
    if(error.empty()) {
      VkDescriptorImageInfo ii[2]={{sampler,view4,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL},{sampler,view5,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL}};
      VkDescriptorBufferInfo bi{output,0,16*4*sizeof(uint32_t)};
      VkWriteDescriptorSet wr[3]{};
      for(uint32_t i=0;i<2;i++){wr[i].sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET;wr[i].dstSet=set;wr[i].dstBinding=i;wr[i].descriptorCount=1;wr[i].descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER;wr[i].pImageInfo=&ii[i];}
      wr[2].sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET;wr[2].dstSet=set;wr[2].dstBinding=2;wr[2].descriptorCount=1;wr[2].descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER;wr[2].pBufferInfo=&bi;
      vkUpdateDescriptorSets(device,3,wr,0,nullptr);
    }
  }
  if(error.empty()) {
    VkPipelineLayoutCreateInfo ci{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO}; ci.setLayoutCount=1; ci.pSetLayouts=&setLayout;
    check(vkCreatePipelineLayout(device,&ci,nullptr,&pipelineLayout),"pipeline layout");
  }
  if(error.empty()) {
    VkShaderModuleCreateInfo ci{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO}; ci.codeSize=sizeof(bc_native_formats_spv); ci.pCode=bc_native_formats_spv;
    check(vkCreateShaderModule(device,&ci,nullptr,&shader),"shader module");
  }
  if(error.empty()) {
    VkPipelineShaderStageCreateInfo st{VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO}; st.stage=VK_SHADER_STAGE_COMPUTE_BIT; st.module=shader; st.pName="main";
    VkComputePipelineCreateInfo ci{VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO}; ci.stage=st; ci.layout=pipelineLayout;
    check(vkCreateComputePipelines(device,VK_NULL_HANDLE,1,&ci,nullptr,&pipeline),"compute pipeline");
  }
  if(error.empty()) {
    VkCommandPoolCreateInfo ci{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO}; ci.queueFamilyIndex=family;
    check(vkCreateCommandPool(device,&ci,nullptr,&commandPool),"command pool");
  }
  VkCommandBuffer cmd=VK_NULL_HANDLE;
  if(error.empty()) {
    VkCommandBufferAllocateInfo ai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO}; ai.commandPool=commandPool; ai.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY; ai.commandBufferCount=1;
    check(vkAllocateCommandBuffers(device,&ai,&cmd),"command buffer");
  }
  if(error.empty()) {
    VkCommandBufferBeginInfo bi{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO}; bi.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT;
    check(vkBeginCommandBuffer(cmd,&bi),"begin command buffer");
    if(error.empty()) {
      VkImageMemoryBarrier barriers[2]{};
      VkImage imgs[2]={image4,image5};
      for(int i=0;i<2;i++){barriers[i].sType=VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER;barriers[i].dstAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;barriers[i].oldLayout=VK_IMAGE_LAYOUT_UNDEFINED;barriers[i].newLayout=VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;barriers[i].srcQueueFamilyIndex=barriers[i].dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;barriers[i].image=imgs[i];barriers[i].subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};}
      vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,0,nullptr,0,nullptr,2,barriers);
      VkBufferImageCopy cp{};cp.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};cp.imageExtent={4,4,1};
      vkCmdCopyBufferToImage(cmd,upload4,image4,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,1,&cp);
      vkCmdCopyBufferToImage(cmd,upload5,image5,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,1,&cp);
      for(int i=0;i<2;i++){barriers[i].srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;barriers[i].dstAccessMask=VK_ACCESS_SHADER_READ_BIT;barriers[i].oldLayout=VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;barriers[i].newLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL;}
      vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,0,0,nullptr,0,nullptr,2,barriers);
      vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pipeline);
      vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pipelineLayout,0,1,&set,0,nullptr);
      vkCmdDispatch(cmd,1,1,1);
      VkBufferMemoryBarrier hb{VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER};hb.srcAccessMask=VK_ACCESS_SHADER_WRITE_BIT;hb.dstAccessMask=VK_ACCESS_HOST_READ_BIT;hb.srcQueueFamilyIndex=hb.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;hb.buffer=output;hb.offset=0;hb.size=16*4*sizeof(uint32_t);
      vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,0,nullptr,1,&hb,0,nullptr);
      check(vkEndCommandBuffer(cmd),"end command buffer");
    }
  }
  if(error.empty()) {
    VkFenceCreateInfo fi{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};check(vkCreateFence(device,&fi,nullptr,&fence),"fence");
    if(error.empty()){VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO};si.commandBufferCount=1;si.pCommandBuffers=&cmd;check(vkQueueSubmit(queue,1,&si,fence),"queue submit");}
    if(error.empty())check(vkWaitForFences(device,1,&fence,VK_TRUE,30000000000ULL),"wait fence");
  }
  if(error.empty()) {
    void* p=nullptr;check(vkMapMemory(device,outputMem,0,16*4*sizeof(uint32_t),0,&p),"map output");
    if(error.empty()) {
      const uint32_t* got=static_cast<const uint32_t*>(p);size_t mismatches=0;
      for(size_t i=0;i<64;i++)if(got[i]!=expected[i])mismatches++;
      vkUnmapMemory(device,outputMem);
      log<<"RGBA channel comparisons: 64\nMismatched channels: "<<mismatches<<"\n";
      log<<(mismatches==0?"BC4 R8_UNORM + BC5 R8G8_UNORM GPU SAMPLING PASSED\n":"BC4/BC5 native-format GPU SAMPLING FAILED\n");
    }
  }
  if(!error.empty())log<<"BC4/BC5 native-format GPU SAMPLING NOT COMPLETED\n"<<error<<"\n";
  cleanup(); const std::string result=log.str(); return env->NewStringUTF(result.c_str());
}
