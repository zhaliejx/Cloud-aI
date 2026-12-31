# AIVink Go

**AIVink Go** is AIVink's independently maintained, refurbished version of [DSH Go](https://github.com/ccch1mneyyy/dsh-Go). It brings AI provider access, a local Linux runtime, files, terminal tools, and Android device interaction into one Android workspace.

## Product identity

- App name: **AIVink Go**
- Android application ID: `xyz.aivink.go`
- Official AIVink website: https://aivink.xyz
- Source repository: https://github.com/zhaliejx/Cloud-aI
- Launcher icon and in-app brand mark: the official AIVink logo, fetched from AIVink's published logo assets during CI.
- Default appearance: dark interface with AIVink electric-blue accent.

The build overlay in `.github/scripts/brand_aivink.py` applies the brand assets and product identity to a pinned DSH Go source revision. It also replaces the upstream About/onboarding copy, disables the upstream anonymous usage reporter and star prompt, and hides the unrelated companion, tavern, pet, whale-island, and community surfaces by default. Core AI, provider, local runtime, file, terminal, plugin, and phone-control functionality is retained.

## Included capabilities

- App-managed Ubuntu/PRoot environment with Node.js and DSH runtime.
- Configurable AI provider endpoints, models, and credentials.
- Local workspaces, file operations, and terminal tools.
- Android screen capture through the platform MediaProjection consent flow.
- Accessibility-based phone interaction, enabled explicitly by the user.
- Voice input and local runtime management.

OpenAI Skydive access remains a separate OpenAI service requirement; configurable provider support does not bypass or replace that service.

## Build

Every push to `main`, pull request targeting `main`, version tag, or manual workflow dispatch runs GitHub Actions.

The workflow:
1. Checks out the wrapper repository.
2. Fetches the pinned DSH Go source revision `8d197d8a9f0f77bdcaf953cc5c05e514425a1032`.
3. Applies the AIVink Go branding overlay and official logo.
4. Builds the bundled ARM64 Ubuntu/PRoot, Node.js, and DSH runtime.
5. Builds and verifies the ARM64 Android APK.
6. Uploads the APK as a 30-day Actions artifact.

Download the latest build from **GitHub → Actions → AIVink Go Android APK → Artifacts**. The workflow produces a debug APK for sideload testing, not a Play Store release-signed package.

## Attribution and license

AIVink Go is a refurbished and independently maintained version of DSH Go, originally created by **ccch1mneyyy and contributors**:

- Upstream project: https://github.com/ccch1mneyyy/dsh-Go
- Pinned upstream revision: https://github.com/ccch1mneyyy/dsh-Go/commit/8d197d8a9f0f77bdcaf953cc5c05e514425a1032
- License: **GNU Affero General Public License v3.0 (AGPL-3.0)**

Upstream copyright and license notices remain with the source. The build-time modifications are provided in this repository so the corresponding source can be reproduced. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and [LICENSE](LICENSE).

AIVink Go is an independent derivative. It is not an official DSH Go, DeepSeek, or OpenAI release and is not endorsed by those projects or their maintainers.
