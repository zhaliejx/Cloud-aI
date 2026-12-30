# Aivink Harness — Android build

This repository builds an Android arm64 APK from a pinned upstream DSH Go source revision. The upstream project is included as a Git submodule pointer at upstream/dsh-go and is fetched sparsely by GitHub Actions to avoid checking out its large non-Android assets.

## Why DSH Go + Skydive

The pinned DSH Go revision already contains an Android Skydive implementation (phone/skydive/SkydiveController, SkydiveProjectionActivity and SkydiveProjectionService), so a separate Joyride code merge is unnecessary and would duplicate the same device-control path. DSH Go also includes its local Ubuntu/PRoot + Node.js + DSH runtime, configurable provider support, local file/terminal tools, Android Accessibility and optional Shizuku/ADB control.

The normal DSH agent/provider path can be configured with supported provider endpoints. The dedicated OpenAI Skydive transport is a separate capability and still requires valid OpenAI/Skydive account access; it is not converted into a generic provider API by this build.

## Build behavior

Every push to main or android-harness, pull request targeting those branches, version tag, or manual workflow dispatch runs GitHub Actions. The workflow:

1. Fetches DSH Go commit 8d197d8a9f0f77bdcaf953cc5c05e514425a1032.
2. Installs Flutter 3.47.7, Java 17 and Node.js 24.22.3.
3. Builds the arm64 Ubuntu/PRoot, Node.js and DSH runtime bundle.
4. Builds the arm64 Android debug APK using the upstream build script.
5. Verifies the APK exists and publishes its SHA-256 checksum.
6. Uploads the APK as a 30-day Actions artifact.

Download it from GitHub → Actions → Android APK → the latest successful run → Artifacts. It is a debug build for sideload testing, not a Play Store release-signed package.

## Permissions and platform boundaries

Phone interaction uses Android Accessibility and/or the upstream Shizuku/ADB path. Screen capture requires Android's explicit MediaProjection approval. These platform permissions cannot be bypassed. The Skydive transport has OpenAI account eligibility requirements independent of the provider used for ordinary DSH agent conversations.

## Upstream and licensing

- Upstream source: https://github.com/ccch1mneyyy/dsh-Go
- Pinned commit: https://github.com/ccch1mneyyy/dsh-Go/commit/8d197d8a9f0f77bdcaf953cc5c05e514425a1032
- License: GNU AGPL-3.0. DSH Go copyright and license notices remain with the upstream source. Any distributed modified build must satisfy the AGPL-3.0 corresponding-source and notice requirements.
- Joyride source is not copied or bundled; the upstream DSH Go Skydive implementation is used instead.

This repository is a build wrapper, not an official DSH Go or OpenAI project.
