# Aivink Harness for Android

A native, local-first Android AI harness. The workspace and command execution stay on the phone; provider requests go directly to the endpoint configured by the user.

## Current implementation

- Native Kotlin and Jetpack Compose interface.
- Configurable OpenAI-compatible Chat Completions endpoint, model ID and API key.
- API key encrypted with Android Keystore AES-GCM before persistence.
- App-private workspace with basic text-file creation, editing and listing.
- Local Android shell commands run as the app UID in the app sandbox. They do not run on a remote server and do not grant root.
- Optional Android Accessibility service for user-enabled Back, Home, Recents and focused-field text entry.
- HTTPS-only provider requests.
- Android APK build; minimum Android 8.0 (API 26).

## Important implementation boundary

This is the first native harness milestone, not a complete DSH Go replacement yet. The current terminal is Android's app-scoped shell, not an Ubuntu/PRoot distribution. A managed Linux rootfs, Node.js/DSH runtime, persistent command sessions, provider tool-call orchestration, MediaProjection screen capture, live frame streaming, voice input and automated vision-to-accessibility action loop remain to be implemented and tested. The Device page states this instead of claiming those features already work.

The Skydive-inspired device actions use Android Accessibility and require the user to enable the service in Android Settings. Screen capture, when implemented, will require Android's explicit MediaProjection consent. The app does not bypass Android permissions.

## Provider configuration

Enter an HTTPS OpenAI-compatible API base URL, model ID and API key in Settings. Example base URL: https://api.openai.com/v1. Requests are sent directly to /chat/completions from the device. Provider compatibility varies; this milestone uses non-streaming text chat.

## Build

Every push to main or android-harness, pull request targeting main, version tag (v*) or manual dispatch runs GitHub Actions.

Open Actions → Android APK and download the aivink-harness-debug-apk-* artifact. This is a debug APK for testing, not a signed Play Store release.

Build command: gradle --no-daemon :app:assembleDebug

APK output: app/build/outputs/apk/debug/app-debug.apk.

## License and upstreams

This initial native implementation does not copy DSH Go or Joyride source. DSH Go is AGPL-3.0 and Joyride has its own repository license; any future source reuse must preserve the applicable license and notices. The app is inspired by their publicly described local-agent and device-interaction workflows, not affiliated with either project.
