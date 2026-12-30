# CloudPhone Android

Native Android client for the CloudPhone hosted Android environment.

## Stack

- Kotlin
- Jetpack Compose / Material 3
- Android Gradle Plugin 8.7.3
- Java 17
- Minimum Android version: Android 8.0 (API 26)
- Target SDK: 35

This is a native Android application. It is not a WebView wrapper.

## Current build

The first milestone includes:
- Native CloudPhone setup screen.
- Persistent server endpoint setting.
- HTTPS-only server health check at `GET /health`.
- Explicit session status so server reachability is not confused with a running Android device.

## Backend integration boundary

The Android APK does not yet start or stream a virtual Android instance. The CloudPhone backend must provide an authenticated session API and WebRTC signalling/media transport before interactive screen streaming and touch input can be enabled. The client intentionally does not pretend that a health check means a device session is ready.

Expected health response:

```json
{
  "status": "ok",
  "service": "cloudphone"
}
```

## Build

Every push to `main`, pull request targeting `main`, version tag (`v*`), or manual workflow dispatch runs the GitHub Actions Android build.

Open the repository's **Actions → Android APK** workflow and download the `cloudphone-debug-apk-*` artifact. The debug APK is installable for testing and is not a Play Store release build.

Local build:

```bash
gradle --no-daemon :app:assembleDebug
```

Output:

`app/build/outputs/apk/debug/app-debug.apk`
