plugins {
    id("com.android.application")
}

android {
    namespace = "org.nativefive.vulkandiagnostic"
    compileSdk = 35
    ndkVersion = "27.2.12479018"

    defaultConfig {
        applicationId = "org.nativefive.vulkandiagnostic"
        minSdk = 26
        targetSdk = 35
        versionCode = 3
        versionName = "1.2-stage6"

        ndk {
            abiFilters += "arm64-v8a"
        }

        externalNativeBuild {
            cmake {
                cppFlags += listOf("-std=c++17", "-Wall", "-Wextra")
            }
        }
    }

    externalNativeBuild {
        cmake {
            path = file("src/main/cpp/CMakeLists.txt")
            version = "3.22.1"
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
        }
    }
}
