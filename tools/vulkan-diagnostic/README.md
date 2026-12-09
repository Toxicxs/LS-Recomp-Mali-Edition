# Mali Vulkan Diagnostic

A small Android app that reports Vulkan device properties and selected capabilities. It does not load game files, game assets, or any upstream game code.

## Build

The GitHub Actions workflow `.github/workflows/mali-vulkan-diagnostic.yml` builds a debug APK on manual dispatch or when files in this directory change.

The workflow installs:
- JDK 17
- Android SDK platform 35 and build-tools 35.0.0
- Android NDK 27.2.12479018
- CMake 3.22.1
- Gradle 8.9

## Run on the target phone

1. Open the repository's **Actions** tab.
2. Select **Mali Vulkan Diagnostic** and run the workflow from the `main` branch.
3. When the run finishes, download the `Mali-Vulkan-Diagnostic` artifact and extract the APK.
4. Install the APK on the target Android phone and open **Mali Vulkan Diagnostic**.
5. Press **Copy diagnostic report** and paste the complete report into the project discussion.

If Android blocks installation, allow installation from the browser/file manager used to open the APK, then disable that permission again afterward.

## Reported capabilities

- GPU name, vendor/device IDs, Vulkan API and driver version
- Buffer device address and descriptor indexing
- 64-bit shader integers and clip-distance support
- BC, ASTC and ETC2 texture-compression feature bits
- BC1/BC3/BC7/ASTC 4x4 sampled-format availability
- Color/depth MSAA sample counts
- Selected Vulkan device extensions

A successful diagnostic report does not prove that the game renderer works. It is only a capability inventory to guide the next engineering step.
