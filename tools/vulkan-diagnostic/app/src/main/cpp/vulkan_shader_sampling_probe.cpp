#include <jni.h>
#include <vulkan/vulkan.h>
#include "shader_sampling_spv.h"
#include <array>
#include <cstdint>
#include <cstring>
#include <string>
#include <sstream>
#include <vector>

namespace {
bool memType(VkPhysicalDevice p,uint32_t bits,VkMemoryPropertyFlags f,uint32_t* out) {
 VkPhysicalDeviceMemoryProperties m{}; vkGetPhysicalDeviceMemoryProperties(p,&m);
 for(uint32_t i=0;i<m.memoryTypeCount;i++) if((bits&(1u<<i)) && (m.memoryTypes[i].propertyFlags&f)==f){*out=i;return true;}
 return false;
}
}
extern "C" JNIEXPORT jstring JNICALL
Java_org_nativefive_vulkandiagnostic_VulkanShaderSamplingProbe_runNative(JNIEnv* env,jclass) {
 std::ostringstream o; o<<"VULKAN COMPUTE SHADER TEXTURE SAMPLING TEST\nSynthetic 8x8 RGBA8 texture; no game data is accessed.\n";
 VkInstance ins=VK_NULL_HANDLE; VkDevice dev=VK_NULL_HANDLE; VkPhysicalDevice phy=VK_NULL_HANDLE; VkQueue q=VK_NULL_HANDLE;
 VkImage img=VK_NULL_HANDLE; VkDeviceMemory imgMem=VK_NULL_HANDLE; VkImageView view=VK_NULL_HANDLE; VkSampler samp=VK_NULL_HANDLE;
 VkBuffer up=VK_NULL_HANDLE,out=VK_NULL_HANDLE; VkDeviceMemory upMem=VK_NULL_HANDLE,outMem=VK_NULL_HANDLE;
 VkDescriptorSetLayout dsl=VK_NULL_HANDLE; VkDescriptorPool dp=VK_NULL_HANDLE; VkPipelineLayout pl=VK_NULL_HANDLE;
 VkShaderModule sm=VK_NULL_HANDLE; VkPipeline pipe=VK_NULL_HANDLE; VkCommandPool cp=VK_NULL_HANDLE; VkFence fence=VK_NULL_HANDLE;
 std::string err; uint32_t family=UINT32_MAX;
 auto fail=[&](VkResult r,const char* s){if(r!=VK_SUCCESS&&err.empty())err=std::string(s)+" VkResult "+std::to_string((int)r);};
 auto clean=[&](){if(dev)vkDeviceWaitIdle(dev);if(fence)vkDestroyFence(dev,fence,nullptr);if(cp)vkDestroyCommandPool(dev,cp,nullptr);
 if(pipe)vkDestroyPipeline(dev,pipe,nullptr);if(sm)vkDestroyShaderModule(dev,sm,nullptr);if(pl)vkDestroyPipelineLayout(dev,pl,nullptr);
 if(dp)vkDestroyDescriptorPool(dev,dp,nullptr);if(dsl)vkDestroyDescriptorSetLayout(dev,dsl,nullptr);
 if(view)vkDestroyImageView(dev,view,nullptr);if(samp)vkDestroySampler(dev,samp,nullptr);
 if(img)vkDestroyImage(dev,img,nullptr);if(imgMem)vkFreeMemory(dev,imgMem,nullptr);
 if(up)vkDestroyBuffer(dev,up,nullptr);if(upMem)vkFreeMemory(dev,upMem,nullptr);
 if(out)vkDestroyBuffer(dev,out,nullptr);if(outMem)vkFreeMemory(dev,outMem,nullptr);
 if(dev)vkDestroyDevice(dev,nullptr);if(ins)vkDestroyInstance(ins,nullptr);};
 VkApplicationInfo ai{VK_STRUCTURE_TYPE_APPLICATION_INFO};ai.pApplicationName="Mali shader sampling";ai.apiVersion=VK_API_VERSION_1_1;
 VkInstanceCreateInfo ici{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ici.pApplicationInfo=&ai;fail(vkCreateInstance(&ici,nullptr,&ins),"vkCreateInstance");
 uint32_t n=0;if(err.empty()){fail(vkEnumeratePhysicalDevices(ins,&n,nullptr),"enumerate devices");if(!n&&err.empty())err="No Vulkan physical device.";}
 if(err.empty()){std::vector<VkPhysicalDevice> v(n);fail(vkEnumeratePhysicalDevices(ins,&n,v.data()),"enumerate devices");if(err.empty())phy=v[0];}
 if(err.empty()){uint32_t c=0;vkGetPhysicalDeviceQueueFamilyProperties(phy,&c,nullptr);std::vector<VkQueueFamilyProperties> v(c);vkGetPhysicalDeviceQueueFamilyProperties(phy,&c,v.data());
 for(uint32_t i=0;i<c;i++)if(v[i].queueCount&&(v[i].queueFlags&VK_QUEUE_COMPUTE_BIT)){family=i;break;}if(family==UINT32_MAX)err="No compute queue family.";}
 if(err.empty()){float pr=1;VkDeviceQueueCreateInfo qi{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qi.queueFamilyIndex=family;qi.queueCount=1;qi.pQueuePriorities=&pr;
 VkDeviceCreateInfo di{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};di.queueCreateInfoCount=1;di.pQueueCreateInfos=&qi;fail(vkCreateDevice(phy,&di,nullptr,&dev),"vkCreateDevice");if(err.empty())vkGetDeviceQueue(dev,family,0,&q);}
 constexpr VkDeviceSize bytes=256, ob=256*sizeof(uint32_t); std::array<uint8_t,bytes> expected{};
 for(uint32_t y=0;y<8;y++)for(uint32_t x=0;x<8;x++){size_t k=(y*8+x)*4;expected[k]=uint8_t(x*29+y*3);expected[k+1]=uint8_t(y*31+x*5);expected[k+2]=uint8_t((x^y)*37);expected[k+3]=255;}
 auto buffer=[&](VkDeviceSize size,VkBufferUsageFlags usage,VkBuffer* b,VkDeviceMemory* m){VkBufferCreateInfo bi{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};bi.size=size;bi.usage=usage;bi.sharingMode=VK_SHARING_MODE_EXCLUSIVE;fail(vkCreateBuffer(dev,&bi,nullptr,b),"create buffer");
 if(err.empty()){VkMemoryRequirements mr{};vkGetBufferMemoryRequirements(dev,*b,&mr);uint32_t t=0;if(!memType(phy,mr.memoryTypeBits,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT,&t))err="No coherent host-visible buffer memory.";
 else{VkMemoryAllocateInfo ma{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};ma.allocationSize=mr.size;ma.memoryTypeIndex=t;fail(vkAllocateMemory(dev,&ma,nullptr,m),"allocate buffer memory");if(err.empty())fail(vkBindBufferMemory(dev,*b,*m,0),"bind buffer");}}};
 if(err.empty())buffer(bytes,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,&up,&upMem);
 if(err.empty())buffer(ob,VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,&out,&outMem);
 if(err.empty()){void* p=nullptr;fail(vkMapMemory(dev,upMem,0,bytes,0,&p),"map upload");if(err.empty()){memcpy(p,expected.data(),bytes);vkUnmapMemory(dev,upMem);}}
 if(err.empty()){VkImageCreateInfo ii{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};ii.imageType=VK_IMAGE_TYPE_2D;ii.format=VK_FORMAT_R8G8B8A8_UNORM;ii.extent={8,8,1};ii.mipLevels=1;ii.arrayLayers=1;ii.samples=VK_SAMPLE_COUNT_1_BIT;ii.tiling=VK_IMAGE_TILING_OPTIMAL;ii.usage=VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT;ii.sharingMode=VK_SHARING_MODE_EXCLUSIVE;fail(vkCreateImage(dev,&ii,nullptr,&img),"create image");
 if(err.empty()){VkMemoryRequirements mr{};vkGetImageMemoryRequirements(dev,img,&mr);uint32_t t=0;if(!memType(phy,mr.memoryTypeBits,VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT,&t)&&!memType(phy,mr.memoryTypeBits,0,&t))err="No compatible image memory.";
 else{VkMemoryAllocateInfo ma{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};ma.allocationSize=mr.size;ma.memoryTypeIndex=t;fail(vkAllocateMemory(dev,&ma,nullptr,&imgMem),"allocate image");if(err.empty())fail(vkBindImageMemory(dev,img,imgMem,0),"bind image");}}}
 if(err.empty()){VkImageViewCreateInfo vi{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO};vi.image=img;vi.viewType=VK_IMAGE_VIEW_TYPE_2D;vi.format=VK_FORMAT_R8G8B8A8_UNORM;vi.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};fail(vkCreateImageView(dev,&vi,nullptr,&view),"create image view");}
 if(err.empty()){VkSamplerCreateInfo si{VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO};si.magFilter=si.minFilter=VK_FILTER_NEAREST;si.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST;si.addressModeU=si.addressModeV=si.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;si.maxLod=0;fail(vkCreateSampler(dev,&si,nullptr,&samp),"create sampler");}
 if(err.empty()){VkDescriptorSetLayoutBinding b[2]{};b[0].binding=0;b[0].descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER;b[0].descriptorCount=1;b[0].stageFlags=VK_SHADER_STAGE_COMPUTE_BIT;
 b[1].binding=1;b[1].descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER;b[1].descriptorCount=1;b[1].stageFlags=VK_SHADER_STAGE_COMPUTE_BIT;VkDescriptorSetLayoutCreateInfo li{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};li.bindingCount=2;li.pBindings=b;fail(vkCreateDescriptorSetLayout(dev,&li,nullptr,&dsl),"descriptor layout");}
 VkDescriptorSet set=VK_NULL_HANDLE;
 if(err.empty()){VkDescriptorPoolSize sz[2]={{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,1},{VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1}};VkDescriptorPoolCreateInfo pi{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};pi.maxSets=1;pi.poolSizeCount=2;pi.pPoolSizes=sz;fail(vkCreateDescriptorPool(dev,&pi,nullptr,&dp),"descriptor pool");
 if(err.empty()){VkDescriptorSetAllocateInfo da{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};da.descriptorPool=dp;da.descriptorSetCount=1;da.pSetLayouts=&dsl;fail(vkAllocateDescriptorSets(dev,&da,&set),"allocate descriptor set");}
 if(err.empty()){VkDescriptorImageInfo im{samp,view,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};VkDescriptorBufferInfo bu{out,0,ob};VkWriteDescriptorSet w[2]{};
 w[0]={VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET};w[0].dstSet=set;w[0].dstBinding=0;w[0].descriptorCount=1;w[0].descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER;w[0].pImageInfo=&im;
 w[1]={VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET};w[1].dstSet=set;w[1].dstBinding=1;w[1].descriptorCount=1;w[1].descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER;w[1].pBufferInfo=&bu;vkUpdateDescriptorSets(dev,2,w,0,nullptr);}}
 if(err.empty()){VkPipelineLayoutCreateInfo li{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};li.setLayoutCount=1;li.pSetLayouts=&dsl;fail(vkCreatePipelineLayout(dev,&li,nullptr,&pl),"pipeline layout");}
 if(err.empty()){VkShaderModuleCreateInfo si{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};si.codeSize=sizeof(shader_sampling_spv);si.pCode=shader_sampling_spv;fail(vkCreateShaderModule(dev,&si,nullptr,&sm),"shader module");}
 if(err.empty()){VkPipelineShaderStageCreateInfo st{VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO};st.stage=VK_SHADER_STAGE_COMPUTE_BIT;st.module=sm;st.pName="main";VkComputePipelineCreateInfo pi{VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO};pi.stage=st;pi.layout=pl;fail(vkCreateComputePipelines(dev,VK_NULL_HANDLE,1,&pi,nullptr,&pipe),"compute pipeline");}
 if(err.empty()){VkCommandPoolCreateInfo pi{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};pi.queueFamilyIndex=family;fail(vkCreateCommandPool(dev,&pi,nullptr,&cp),"command pool");}
 VkCommandBuffer cmd=VK_NULL_HANDLE;
 if(err.empty()){VkCommandBufferAllocateInfo ca{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};ca.commandPool=cp;ca.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;ca.commandBufferCount=1;fail(vkAllocateCommandBuffers(dev,&ca,&cmd),"command buffer");}
 if(err.empty()){VkCommandBufferBeginInfo bi{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};bi.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT;fail(vkBeginCommandBuffer(cmd,&bi),"begin command");
 if(err.empty()){VkImageMemoryBarrier a{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};a.dstAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;a.oldLayout=VK_IMAGE_LAYOUT_UNDEFINED;a.newLayout=VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;a.srcQueueFamilyIndex=a.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;a.image=img;a.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,0,nullptr,0,nullptr,1,&a);
 VkBufferImageCopy cpb{};cpb.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};cpb.imageExtent={8,8,1};vkCmdCopyBufferToImage(cmd,up,img,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,1,&cpb);
 VkImageMemoryBarrier b{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};b.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;b.dstAccessMask=VK_ACCESS_SHADER_READ_BIT;b.oldLayout=VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;b.newLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL;b.srcQueueFamilyIndex=b.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;b.image=img;b.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,0,0,nullptr,0,nullptr,1,&b);
 vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pipe);vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pl,0,1,&set,0,nullptr);vkCmdDispatch(cmd,1,1,1);
 VkBufferMemoryBarrier hb{VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER};hb.srcAccessMask=VK_ACCESS_SHADER_WRITE_BIT;hb.dstAccessMask=VK_ACCESS_HOST_READ_BIT;hb.srcQueueFamilyIndex=hb.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;hb.buffer=out;hb.offset=0;hb.size=ob;vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,0,nullptr,1,&hb,0,nullptr);fail(vkEndCommandBuffer(cmd),"end command");}}
 if(err.empty()){VkFenceCreateInfo fi{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};fail(vkCreateFence(dev,&fi,nullptr,&fence),"fence");if(err.empty()){VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO};si.commandBufferCount=1;si.pCommandBuffers=&cmd;fail(vkQueueSubmit(q,1,&si,fence),"submit");}if(err.empty())fail(vkWaitForFences(dev,1,&fence,VK_TRUE,30000000000ULL),"wait fence");}
 if(err.empty()){void* p=nullptr;fail(vkMapMemory(dev,outMem,0,ob,0,&p),"map shader result");if(err.empty()){const uint32_t* got=(const uint32_t*)p;size_t mism=0,first=256;uint32_t firstGot=0;for(size_t i=0;i<256;i++)if(got[i]!=expected[i]){if(first==256){first=i;firstGot=got[i];}mism++;}
 vkUnmapMemory(dev,outMem);o<<"Texture: 8x8 VK_FORMAT_R8G8B8A8_UNORM\nShader: compute-stage texelFetch; nearest sampler\nRGBA channel comparisons: 256\nMismatched channels: "<<mism<<"\n";
 if(!mism)o<<"VULKAN SHADER TEXTURE SAMPLING PASSED\n";else o<<"VULKAN SHADER TEXTURE SAMPLING FAILED; first mismatch "<<first<<" expected "<<(int)expected[first]<<" got "<<firstGot<<"\n";}}
 if(!err.empty())o<<"VULKAN SHADER TEXTURE SAMPLING NOT COMPLETED\n"<<err<<"\n";
 clean();std::string s=o.str();return env->NewStringUTF(s.c_str());
}
