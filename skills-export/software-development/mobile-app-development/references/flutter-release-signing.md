# Flutter Release Signing — Keystore + Gradle Config

## Generate Keystore
```bash
cd android
keytool -genkey -v -keystore release.keystore -alias release \
  -keyalg RSA -keysize 2048 -validity 10000 \
  -storepass YOUR_STORE_PASSWORD -keypass YOUR_KEY_PASSWORD \
  -dname "CN=Your Name, OU=Your Unit, O=Your Org, L=City, S=State, C=US"
```
**Never commit** `release.keystore` or `keystore.properties`.

## Create `android/keystore.properties`
```
storeFile=../release.keystore
storePassword=YOUR_STORE_PASSWORD
keyAlias=release
keyPassword=YOUR_KEY_PASSWORD
```
Add to `.gitignore`:
```
android/release.keystore
android/keystore.properties
```

## Update `android/app/build.gradle`
```gradle
def keystorePropertiesFile = rootProject.file("keystore.properties")
def keystoreProperties = new Properties()
if (keystorePropertiesFile.exists()) {
    keystoreProperties.load(new FileInputStream(keystorePropertiesFile))
}

android {
    namespace 'com.your.app'
    compileSdkVersion 34
    ndkVersion flutter.ndkVersion

    compileOptions {
        sourceCompatibility JavaVersion.VERSION_1_8
        targetCompatibility JavaVersion.VERSION_1_8
    }

    defaultConfig {
        applicationId "com.your.app"
        minSdkVersion 24
        targetSdkVersion 34
        versionCode flutterVersionCode.toInteger()
        versionName flutterVersionName
    }

    signingConfigs {
        release {
            keyAlias keystoreProperties['keyAlias']
            keyPassword keystoreProperties['keyPassword']
            storeFile keystoreProperties['storeFile'] ? file(keystoreProperties['storeFile']) : null
            storePassword keystoreProperties['storePassword']
        }
    }

    buildTypes {
        release {
            signingConfig signingConfigs.release
            minifyEnabled true
            shrinkResources true
            proguardFiles getDefaultProguardFile('proguard-android.txt'), 'proguard-rules.pro'
        }
    }
}

flutter {
    source '../..'
}

dependencies {
    implementation "androidx.core:core-ktx:1.10.0"
}
```

## Build Release APKs
```bash
flutter build apk --release --split-per-abi
# Outputs:
# build/app/outputs/flutter-apk/app-armeabi-v7a-release.apk
# build/app/outputs/flutter-apk/app-arm64-v8a-release.apk
# build/app/outputs/flutter-apk/app-x86_64-release.apk
```

## Verify Signature
```bash
apksigner verify --print-certs build/app/outputs/flutter-apk/app-arm64-v8a-release.apk
```

## Common Issues
| Issue | Fix |
|-------|-----|
| "keystore password was incorrect" | Escape `$`, `!`, `*` in `keystore.properties` or use simple passwords |
| "Keystore file not found" | Path in `keystore.properties` is relative to `android/app/` — use `../release.keystore` |
| "Key alias not found" | `keyAlias` must match `-alias` used in `keytool` |
| Build hangs on "Gradle task assembleRelease" | `flutter clean` then rebuild |