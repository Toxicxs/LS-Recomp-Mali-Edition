plugins {
    id("com.android.application")
}

android {
    namespace = "org.nativefive.compilerselftest"
    compileSdk = 35

    defaultConfig {
        applicationId = "org.nativefive.compilerselftest"
        minSdk = 26
        targetSdk = 28
        versionCode = 1
        versionName = "0.1-experimental"

        ndk {
            abiFilters += "arm64-v8a"
        }
    }

    sourceSets {
        getByName("main") {
            jniLibs.srcDir("src/main/jniLibs")
        }
    }

    packaging {
        jniLibs {
            useLegacyPackaging = true
            keepDebugSymbols += setOf("**/libclang.so", "**/liblld.so")
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
        }
    }
}
