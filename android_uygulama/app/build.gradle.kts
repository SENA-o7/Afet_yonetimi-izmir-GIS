plugins {
    id("com.android.application")
}

android {
    namespace = "tr.bayrakli.guvenlirota"
    compileSdk = 36

    defaultConfig {
        applicationId = "tr.bayrakli.guvenlirota"
        minSdk = 24
        targetSdk = 36
        versionCode = 1
        versionName = "1.0"
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    // Web uygulamasinin kopyasini tutmuyoruz: dogrudan uygulama_verisi klasorunu "assets" olarak paketliyoruz.
    // 09_uygulama_verisi.py yeniden calistirilinca APK de guncel veriyle derlenir.
    sourceSets["main"].assets.srcDirs("../../uygulama_verisi")
    androidResources {
        ignoreAssetsPattern = "!*.bat:!.*"
    }
}

dependencies {
    implementation("androidx.webkit:webkit:1.14.0")   // WebViewAssetLoader
}
