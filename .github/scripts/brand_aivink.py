#!/usr/bin/env python3
"""Apply the AIVink Go white-label layer to the pinned DSH Go source tree.

The upstream source is kept intact as a pinned, auditable base. This script
contains every build-time source modification so the AGPL corresponding
source remains reproducible from this repository.
"""
from __future__ import annotations

import re
import shutil
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageOps, ImageDraw

ROOT = Path(sys.argv[1]).resolve()
APP = ROOT / "app"
ANDROID = APP / "android/app/src/main"
RES = ANDROID / "res"
BRAND_DIR = APP / "assets/brand"
BRAND_DIR.mkdir(parents=True, exist_ok=True)

LOGO_URLS = [
    "https://aivink.xyz/assets/logos/aivink-128.webp",
    "https://aivink.xyz/assets/logos/aivink-64.png?v=4",
]
logo_bytes = None
source_url = None
for url in LOGO_URLS:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "AIVink-Go-Android-Build/1.0"})
        with urllib.request.urlopen(req, timeout=30) as response:
            data = response.read(2 * 1024 * 1024 + 1)
        if len(data) > 2 * 1024 * 1024:
            raise RuntimeError("logo exceeds 2 MiB")
        # Decode before accepting the asset.
        import io
        with Image.open(io.BytesIO(data)) as probe:
            probe.verify()
        logo_bytes, source_url = data, url
        break
    except Exception as exc:
        print(f"Logo source unavailable ({url}): {exc}", flush=True)

if logo_bytes is None:
    raise SystemExit("Could not retrieve the official AIVink logo from either published asset URL.")

import io
with Image.open(io.BytesIO(logo_bytes)) as image:
    image = image.convert("RGBA")
    scale = min(512 / image.width, 512 / image.height)
    image = image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))), Image.Resampling.LANCZOS)
    logo = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    logo.alpha_composite(image, ((512 - image.width) // 2, (512 - image.height) // 2))
logo_path = BRAND_DIR / "aivink_logo.png"
logo.save(logo_path, format="PNG", optimize=True)
print(f"Using AIVink logo: {source_url}; source={Image.open(logo_path).size}", flush=True)

# Build a dark AIVink launcher tile and a transparent adaptive foreground.
tile = Image.new("RGBA", (512, 512), (5, 8, 10, 255))
mark = Image.open(logo_path).convert("RGBA")
mark = mark.resize((408, 408), Image.Resampling.LANCZOS)
tile.alpha_composite(mark, ((512 - mark.width) // 2, (512 - mark.height) // 2))
foreground = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
mark = Image.open(logo_path).convert("RGBA")
mark = mark.resize((340, 340), Image.Resampling.LANCZOS)
foreground.alpha_composite(mark, ((512 - mark.width) // 2, (512 - mark.height) // 2))

density = {"xxxhdpi": 4, "xxhdpi": 3, "xhdpi": 2, "hdpi": 1.5, "mdpi": 1}
for folder in RES.glob("mipmap-*"):
    if not folder.is_dir() or folder.name == "mipmap-anydpi-v26":
        continue
    scale = next((v for k, v in density.items() if folder.name.endswith(k)), 1)
    for target in folder.glob("ic_launcher*.png"):
        is_foreground = "foreground" in target.stem
        dp = 108 if is_foreground else 48
        size = int(dp * scale)
        src = foreground if is_foreground else tile
        src.resize((size, size), Image.Resampling.LANCZOS).save(target, format="PNG", optimize=True)

# All launcher aliases and icon-picker variants resolve to the same AIVink mark.
for xml in (RES / "mipmap-anydpi-v26").glob("ic_launcher*.xml"):
    xml.write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
        '    <background android:drawable="@drawable/ic_launcher_background" />\n'
        '    <foreground android:drawable="@mipmap/ic_launcher_foreground" />\n'
        '    <monochrome android:drawable="@drawable/ic_launcher_monochrome" />\n'
        '</adaptive-icon>\n',
        encoding="utf-8",
    )

background_xml = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
    '    android:width="108dp" android:height="108dp"\n'
    '    android:viewportWidth="108" android:viewportHeight="108">\n'
    '    <path android:fillColor="#FF05080A" android:pathData="M0,0h108v108h-108z" />\n'
    '</vector>\n'
)
for xml in (RES / "drawable").glob("ic_launcher*background.xml"):
    xml.write_text(background_xml, encoding="utf-8")
(RES / "drawable/ic_launcher_background.xml").write_text(background_xml, encoding="utf-8")
(RES / "drawable/ic_launcher_monochrome.xml").write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<bitmap xmlns:android="http://schemas.android.com/apk/res/android"\n'
    '    android:src="@mipmap/ic_launcher_foreground" android:gravity="center" />\n',
    encoding="utf-8",
)

# Add the exact logo asset to Flutter's asset bundle.
pubspec = APP / "pubspec.yaml"
text = pubspec.read_text(encoding="utf-8")
asset_line = "    - assets/brand/aivink_logo.png"
if asset_line not in text:
    if re.search(r"(?m)^  assets:\s*$", text):
        text = re.sub(r"(?m)^(  assets:\s*)$", r"\1\n" + asset_line, text, count=1)
    else:
        text = text.rstrip() + "\n\n  assets:\n" + asset_line + "\n"
text = re.sub(r"(?m)^version: .*$", "version: 1.0.0+1", text, count=1)
pubspec.write_text(text, encoding="utf-8")

# Android identity: a fresh package ID prevents an accidental DSH Go data/signature collision.
gradle = APP / "android/app/build.gradle.kts"
text = gradle.read_text(encoding="utf-8")
text = text.replace('applicationId = "io.github.ccch1mneyyy.dsh_app"', 'applicationId = "xyz.aivink.go"')
text = text.replace('runBuild -> "DSH Run"', 'runBuild -> "AIVink Go Preview"')
text = text.replace('remoteChat -> "DSH Go Chat"', 'remoteChat -> "AIVink Go Chat"')
text = text.replace('sideBuild -> "DSH Go 测试"', 'sideBuild -> "AIVink Go Dev"')
text = text.replace('else -> "DSH Go"', 'else -> "AIVink Go"')
gradle.write_text(text, encoding="utf-8")


# Native notifications and foreground-service titles use a Kotlin-side app-name constant.
native_strings = APP / "android/app/src/main/kotlin/io/github/ccch1mneyyy/dsh_app/i18n/AppStrings.kt"
text = native_strings.read_text(encoding="utf-8")
text = text.replace('const val APP_NAME = "DSH Go"', 'const val APP_NAME = "AIVink Go"')
native_strings.write_text(text, encoding="utf-8")

# The in-app wordmark is used by the drawer, welcome page, and spoken labels.
brand = APP / "lib/ui/shell/brand_mark.dart"
text = brand.read_text(encoding="utf-8")
text = text.replace("static const aspect = BrandGlyph.aspect;", "static const aspect = 1.0;")
text = re.sub(
    r"static final visualCentre = Offset\([\s\S]*?\n  \);",
    "static const visualCentre = Offset(0.5, 0.5);",
    text,
    count=1,
)
text = re.sub(
    r"static Offset opticalShift\(double size\) =>[\s\S]*?;",
    "static Offset opticalShift(double size) => Offset.zero;",
    text,
    count=1,
)
pattern = re.compile(
    r"  @override\n  Widget build\(BuildContext context\) \{\n    final style = tile[\s\S]*?\n  \}\n\}\n\nenum _Style",
    re.MULTILINE,
)
replacement = """  @override
  Widget build(BuildContext context) {
    final logo = Image.asset(
      'assets/brand/aivink_logo.png',
      width: size,
      height: size,
      fit: BoxFit.contain,
      filterQuality: FilterQuality.high,
    );
    final child = tile
        ? DecoratedBox(
            decoration: BoxDecoration(
              color: const Color(0xFF05080A),
              borderRadius: BorderRadius.circular(size * 0.22),
            ),
            child: Padding(padding: EdgeInsets.all(size * 0.08), child: logo),
          )
        : color == null
            ? logo
            : Opacity(opacity: 0.58, child: logo);
    return Semantics(label: AppInfo.wordmark, image: true, child: SizedBox(
      width: size * aspect,
      height: size,
      child: child,
    ));
  }
}

enum _Style"""
text, count = pattern.subn(replacement, text, count=1)
if count != 1:
    raise SystemExit("Could not patch BrandMark.build safely.")
brand.write_text(text, encoding="utf-8")

# AIVink app metadata. The upstream project is credited, never presented as the app brand.
(APP / "lib/state/app_info.dart").write_text("""/// AIVink Go product metadata.
abstract final class AppInfo {
  static const version = String.fromEnvironment('DSH_APP_VERSION', defaultValue: '1.0.0+1');
  static String get displayVersion {
    final parts = version.split('+');
    return parts.length == 2 ? '${parts[0]} (${parts[1]})' : version;
  }

  static const name = 'AIVink Go';
  static const wordmark = 'AIVink';
  static const slogan = 'One gateway. Endless intelligence.';
  static const disclaimer =
      'AIVink Go is a refurbished and independently maintained version of DSH Go. '
      'Original project by ccch1mneyyy and contributors: https://github.com/ccch1mneyyy/dsh-Go. '
      'AIVink Go is an independent project and is not affiliated with or endorsed by the DSH Go '
      'maintainers, DeepSeek, or OpenAI. This derivative is distributed under the GNU AGPL-3.0.';

  static const officialRepo = 'zhaliejx/Cloud-aI';
  static const officialRepoHost = 'github.com/\u0024officialRepo';
  static const officialRepoUrl = 'https://github.com/\u0024officialRepo';
  static const officialWebsiteHost = 'aivink.xyz';
  static const officialWebsiteUrl = 'https://aivink.xyz';

  static const author = 'ccch1mneyyy';
  static const authorWebsiteHost = 'chimneys.ai';
  static const authorWebsiteUrl = 'https://chimneys.ai';
  static const authorBilibiliName = 'ccchimneyyy';
  static const authorBilibiliUrl = 'https://b23.tv/9WBns6Y';
  static const authorXHandle = '@cccch1mneyyyy';
  static const authorXUrl = 'https://x.com/cccch1mneyyyy';
  static const authorGithubUrl = 'https://github.com/ccch1mneyyy';
  static const deepseekPlatform = 'https://platform.deepseek.com/api_keys';
  static const remoteConsole = 'https://dsh.r2049.cn/app';
  static const remoteProject = 'liguobao/ds-harness-remote';
  static const remoteProjectUrl = 'https://github.com/\u0024remoteProject';
}
""", encoding="utf-8")

# Point the in-app update checker at AIVink's own repository and domain.
update = APP / "lib/update/update_config.dart"
text = update.read_text(encoding="utf-8")
text = text.replace("const updateRepo = 'ccch1mneyyy/dsh-go';", "const updateRepo = 'zhaliejx/Cloud-aI';")
text = text.replace("const updateMirrorOrigin = 'https://go.chimneys.ai';", "const updateMirrorOrigin = 'https://aivink.xyz';")
text = text.replace("const updateDownloadOrigin = 'https://dl.chimneys.ai';", "const updateDownloadOrigin = 'https://aivink.xyz';")
text = text.replace("UpdateMirror(id: 'dshgo', label:", "UpdateMirror(id: 'aivink', label:")
update.write_text(text, encoding="utf-8")

# Remove upstream-only About content and replace it with concise AIVink identity and credit.
(APP / "lib/ui/settings/about_page.dart").write_text("""import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../state/app_info.dart';
import '../../state/update_state.dart';
import '../shell/brand_mark.dart';
import '../shell/page_frame.dart';
import '../theme/theme.dart';
import '../update/update_tiles.dart';
import 'settings_widgets.dart';

String installedVersionLabel(WidgetRef ref) {
  final installed = ref.watch(appUpdateProvider.select((s) => s.current));
  return installed.build == null ? installed.name : '${installed.name} (${installed.build})';
}

class AboutPage extends ConsumerWidget {
  const AboutPage({super.key});

  Future<void> _open(String url) async {
    await launchUrl(Uri.parse(url), mode: LaunchMode.externalApplication);
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final version = installedVersionLabel(ref);
    final theme = Theme.of(context);
    final colors = DshColors.of(context);
    return AppPage.list(
      title: 'About AIVink Go',
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(24, 20, 24, 18),
          child: Column(
            children: [
              const BrandMark(size: 76, tile: true),
              const SizedBox(height: 16),
              Text(AppInfo.name, style: theme.textTheme.titleLarge),
              const SizedBox(height: 6),
              Text(AppInfo.slogan, textAlign: TextAlign.center,
                style: theme.textTheme.bodyMedium?.copyWith(color: colors.textTertiary)),
              const SizedBox(height: 12),
              Text(
                'A local-first AI harness for your providers, tools, files, and Android device.',
                textAlign: TextAlign.center,
                style: theme.textTheme.bodySmall?.copyWith(color: colors.textTertiary),
              ),
            ],
          ),
        ),
        SettingsSection(
          children: [
            SettingsTile(title: 'Version', subtitle: version),
            const AppUpdateTiles(),
            SettingsTile(
              title: 'AIVink source code',
              subtitle: AppInfo.officialRepoHost,
              onTap: () => _open(AppInfo.officialRepoUrl),
            ),
            SettingsTile(
              title: 'AIVink website',
              subtitle: AppInfo.officialWebsiteHost,
              onTap: () => _open(AppInfo.officialWebsiteUrl),
            ),
          ],
        ),
        SettingsSection(
          title: 'Project credits',
          children: [
            SettingsTile(
              title: 'DSH Go — original project',
              subtitle: 'Created by ccch1mneyyy and contributors',
              onTap: () => _open('https://github.com/ccch1mneyyy/dsh-Go'),
            ),
            SettingsTile(
              title: 'GNU AGPL-3.0 license',
              subtitle: 'AIVink Go is a refurbished, independently maintained DSH Go derivative.',
              onTap: () => showLicensePage(
                context: context,
                applicationName: AppInfo.name,
                applicationVersion: version,
                applicationIcon: const Padding(
                  padding: EdgeInsets.all(12),
                  child: BrandMark(size: 56, tile: true),
                ),
                applicationLegalese: AppInfo.disclaimer,
              ),
            ),
          ],
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(24, 8, 24, 20),
          child: Text(
            AppInfo.disclaimer,
            textAlign: TextAlign.center,
            style: theme.textTheme.labelSmall?.copyWith(color: colors.textTertiary),
          ),
        ),
      ],
    );
  }
}
""", encoding="utf-8")

# Replace the DSH anti-piracy / author profile onboarding notice with AIVink sources.
(APP / "lib/ui/onboarding/official_channels_page.dart").write_text("""import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../state/app_info.dart';
import '../common/fade_in.dart';
import '../settings/settings_widgets.dart';
import '../theme/app_icons.dart';
import '../theme/theme.dart';
import 'onboarding_scaffold.dart';

class OfficialChannelsPage extends StatelessWidget {
  const OfficialChannelsPage({super.key, required this.onContinue});
  final VoidCallback onContinue;

  Future<void> _open(String url) async {
    await launchUrl(Uri.parse(url), mode: LaunchMode.externalApplication);
  }

  @override
  Widget build(BuildContext context) {
    final colors = DshColors.of(context);
    return OnboardingScaffold(
      showRuntime: false,
      children: [
        const Spacer(),
        FadeSlideIn(
          index: 0,
          child: OnboardingHeader(
            icon: AppIcons.info,
            iconBackground: colors.warningContainer,
            iconColor: colors.onWarningContainer,
            title: 'Welcome to AIVink Go',
            message: 'AIVink Go brings your AI providers, local tools, files, and Android controls into one workspace.',
          ),
        ),
        const SizedBox(height: 20),
        FadeSlideIn(
          index: 1,
          child: SettingsSection(
            margin: EdgeInsets.zero,
            title: 'Official AIVink sources',
            children: [
              SettingsTile(
                title: 'AIVink Go source code',
                subtitle: AppInfo.officialRepoHost,
                onTap: () => _open(AppInfo.officialRepoUrl),
              ),
              SettingsTile(
                title: 'AIVink website',
                subtitle: AppInfo.officialWebsiteHost,
                onTap: () => _open(AppInfo.officialWebsiteUrl),
              ),
            ],
          ),
        ),
        const Spacer(flex: 2),
        const SizedBox(height: 20),
        FadeSlideIn(
          index: 2,
          child: FilledButton(
            key: const ValueKey('official-channels-continue'),
            onPressed: onContinue,
            child: const Text('Continue'),
          ),
        ),
      ],
    );
  }
}
""", encoding="utf-8")

# Welcome screen: no DSH usage-statistics consent or telemetry prompt.
welcome = APP / "lib/ui/onboarding/welcome_page.dart"
text = welcome.read_text(encoding="utf-8")
text = text.replace("import 'usage_notice_row.dart';\n", "")
text = text.replace(
    "        const FadeSlideIn(delay: Duration(milliseconds: 280), child: UsageNoticeRow()),",
    """        FadeSlideIn(
          delay: const Duration(milliseconds: 280),
          child: Text(
            'Your providers. Your tools. Your device.',
            textAlign: TextAlign.center,
            style: theme.textTheme.labelSmall?.copyWith(color: colors.textTertiary),
          ),
        ),""",
)
welcome.write_text(text, encoding="utf-8")

# Disable the upstream anonymous usage reporter and upstream star-prompt startup hook.
appdart = APP / "lib/app.dart"
text = appdart.read_text(encoding="utf-8")
text = text.replace("    ref.read(usageStatsProvider);\n", "")
text = text.replace("    if (ref.read(starPromptGateProvider)) ref.read(starPromptProvider);\n", "")
text = text.replace("    ref.read(companionInitiativeProvider);\n", "")
text = text.replace("import 'usage/usage_stats.dart';\n", "")
text = text.replace("import 'state/star_prompt.dart' show starPromptGateProvider, starPromptProvider;\n", "")
text = text.replace("import 'companion/companion_initiative_owner.dart' show companionInitiativeProvider;\n", "")
appdart.write_text(text, encoding="utf-8")

# Hide the DSH-specific companion, tavern, pet, whale-island and community surfaces by default.
slim = APP / "lib/state/slim_mode_state.dart"
text = slim.read_text(encoding="utf-8")
text = text.replace(
    "class SlimModeState {\n  const SlimModeState({this.hidden = const {}, this.loaded = false});",
    """const _aivinkDefaultHiddenFeatures = <SlimFeature>{
  SlimFeature.companion,
  SlimFeature.tavern,
  SlimFeature.pets,
  SlimFeature.whaleIsland,
  SlimFeature.community,
};

class SlimModeState {
  const SlimModeState({this.hidden = _aivinkDefaultHiddenFeatures, this.loaded = false});"""
)
text = text.replace("    var hidden = const <SlimFeature>{};", "    var hidden = _aivinkDefaultHiddenFeatures;")
text = text.replace(
    "      hidden = {for (final name in prefs.getStringList(key) ?? const <String>[]) ?names[name]};",
    """      final saved = prefs.getStringList(key);
      hidden = saved == null
          ? _aivinkDefaultHiddenFeatures
          : {for (final name in saved) ?names[name]};"""
)
slim.write_text(text, encoding="utf-8")

# AIVink's signature dark surface and electric-blue accent are the fresh-install defaults.
appearance = APP / "lib/state/appearance_state.dart"
text = appearance.read_text(encoding="utf-8")
text = text.replace("this.source = AccentSource.preset,", "this.source = AccentSource.custom,")
text = text.replace("this.customColor = defaultCustom,", "this.customColor = 0xFF3B82F6,")
text = text.replace("static const defaultCustom = 0xFF5F7A55;", "static const defaultCustom = 0xFF3B82F6;")
appearance.write_text(text, encoding="utf-8")

settings = APP / "lib/state/settings_state.dart"
text = settings.read_text(encoding="utf-8")
text = text.replace("this.themeMode = ThemeMode.system,", "this.themeMode = ThemeMode.dark,")
text = text.replace("orElse: () => ThemeMode.system,", "orElse: () => ThemeMode.dark,")
settings.write_text(text, encoding="utf-8")

# Keep brand names in localized copy consistent. The DSH Go name remains in About/credits only.
l10n = APP / "lib/l10n/parts"
for arb in l10n.glob("*.arb"):
    data = arb.read_text(encoding="utf-8")
    data = data.replace("DSH Go", "AIVink Go")
    arb.write_text(data, encoding="utf-8")

# Remove upstream brand mentions from the in-app English guide copy, without changing source identifiers.
guide_dir = APP / "assets/skills/dsh-go-guide"
if guide_dir.exists():
    for doc in guide_dir.glob("en-*.md"):
        data = doc.read_text(encoding="utf-8")
        data = data.replace("DSH Go", "AIVink Go")
        doc.write_text(data, encoding="utf-8")


# AIVink Go does not participate in DSH Go's anonymous usage-reporting service.
usage_net = APP / "lib/usage/usage_net.dart"
text = usage_net.read_text(encoding="utf-8")
text = text.replace(
    "static bool active = kReleaseMode || usageEndpointFrom(_endpointOverride) != null;",
    "static bool active = false;",
)
usage_net.write_text(text, encoding="utf-8")

# Remove the upstream post-launch analytics prompt and privacy-page usage switch.
root_gate = APP / "lib/ui/shell/root_gate.dart"
text = root_gate.read_text(encoding="utf-8")
text = text.replace("import 'usage_upgrade_notice.dart';\n", "")
text = text.replace(
    "child = UsageUpgradeNotice(child: widget.home ?? const ModeHome());",
    "child = widget.home ?? const ModeHome();",
)
root_gate.write_text(text, encoding="utf-8")

privacy = APP / "lib/ui/settings/privacy_page.dart"
text = privacy.read_text(encoding="utf-8")
text = text.replace("        const UsageStatsSection(),\n", "")
privacy.write_text(text, encoding="utf-8")

# Voice recognition and chat metrics remain local functionality, but their upstream analytics hooks are removed.
voice = APP / "lib/ui/chat/voice/chat_voice.dart"
text = voice.read_text(encoding="utf-8")
text = text.replace(
    "    onRecognized: () {\n      if (mounted()) ref.read(usageStatsProvider.notifier).count(UsageCount.voice);\n    },\n",
    "",
)
voice.write_text(text, encoding="utf-8")


# Strip the setup-flow usage ledger hooks and its consent/upgrade notices.
text = root_gate.read_text(encoding="utf-8")
text = re.sub(
    r"  void Function\(UsageOutcome, \{UsageOperation\? actual\}\)\? _setupUsage;\n\n  void _observeSetup\(UsageOperation kind\) \{[\s\S]*?\n  \}\n\n",
    "",
    text,
    count=1,
)
text = re.sub(
    r"    if \(step == null\) \{\n      _setupUsage\?\.call\(UsageOutcome\.ready\);\n      _setupUsage = null;\n    \}\n",
    "",
    text,
    count=1,
)
for line in [
    "    _observeSetup(UsageOperation.onboardingLocal);\n",
    "    _observeSetup(UsageOperation.onboardingRemote);\n",
    "    _observeSetup(UsageOperation.onboardingTavern);\n",
    "    _setupUsage?.call(UsageOutcome.cancelled);\n",
    "      _setupUsage = null;\n",
    "    unawaited(showUsagePrivacyNotice(context, platform: ref.read(operatingSystemProvider)));\n",
    "import '../../usage/usage_stats.dart';\n",
]:
    text = text.replace(line, "")
root_gate.write_text(text, encoding="utf-8")

# Remove the usage-analytics controls from Privacy settings.
privacy = APP / "lib/ui/settings/privacy_page.dart"
text = privacy.read_text(encoding="utf-8")
text = text.replace("import 'usage_stats_section.dart';\n", "")
privacy.write_text(text, encoding="utf-8")


# Keep a single AIVink launcher identity; remove the upstream multi-icon picker.
appearance_page = APP / "lib/ui/settings/appearance/appearance_page.dart"
text = appearance_page.read_text(encoding="utf-8")
text = re.sub(
    r"        SettingsSection\(\n          title: l10n\.pluginsAppIcon,[\s\S]*?\n        \),\n",
    "",
    text,
    count=1,
)
text = text.replace("import 'app_icon_picker.dart';\n", "")
appearance_page.write_text(text, encoding="utf-8")


# Keep the first-run path focused on the AIVink harness, not upstream companion modes.
flow = APP / "lib/ui/onboarding/onboarding_flow.dart"
text = flow.read_text(encoding="utf-8")
text = text.replace("        onTavern: widget.onTavern,\n", "")
flow.write_text(text, encoding="utf-8")

slim_page = APP / "lib/ui/onboarding/slim_step.dart"
slim_page.write_text("""import 'package:flutter/material.dart';

import '../theme/theme.dart';
import 'onboarding_scaffold.dart';

class SlimStepPage extends StatelessWidget {
  const SlimStepPage({super.key, required this.onDone});

  final VoidCallback onDone;

  @override
  Widget build(BuildContext context) {
    final colors = DshColors.of(context);
    return OnboardingScaffold(
      children: [
        const Spacer(),
        OnboardingHeader(
          icon: Icons.tune_rounded,
          iconBackground: colors.warningContainer,
          iconColor: colors.onWarningContainer,
          title: 'Your AIVink workspace',
          message: 'AIVink Go keeps the focus on AI chat, local tools, files, and Android device controls.',
        ),
        const Spacer(flex: 2),
        FilledButton(onPressed: onDone, child: const Text('Continue')),
      ],
    );
  }
}
""", encoding="utf-8")

# The upstream slim-mode feature catalogue is not exposed in AIVink settings.
interface_page = APP / "lib/ui/settings/interface_page.dart"
text = interface_page.read_text(encoding="utf-8")
text = text.replace("import 'slim_mode_section.dart';\n", "")
text = text.replace("        const SlimModeSection(),\n", "")
interface_page.write_text(text, encoding="utf-8")



# Do not start companion/pet residency bridges or DSH's local visit-day counters.
appdart = APP / "lib/app.dart"
text = appdart.read_text(encoding="utf-8")
for line in [
    "import 'companion/companion_always_on.dart' show companionAlwaysOnOwnerProvider;\n",
    "import 'companion/companion_residency.dart' show companionResidencyProvider;\n",
    "import 'companion/companion_state.dart' show companionPhoneSessionsBridgeProvider;\n",
    "import 'pets/pet_overlay_bridge.dart' show petOverlayBridgeProvider;\n",
    "import 'pets/pet_sheets.dart';\n",
    "import 'state/talk_days_state.dart' show talkDaysProvider;\n",
    "import 'state/visit_days_state.dart' show visitDaysProvider;\n",
    "      ref.watch(companionPhoneSessionsBridgeProvider);\n",
    "    ref.watch(companionAlwaysOnOwnerProvider);\n",
    "      ref.listen(visitDaysProvider, (_, _) {});\n",
    "      ref.listen(talkDaysProvider, (_, _) {});\n",
    "    PetSheets.instance.trim();\n",
]:
    text = text.replace(line, "")
text = re.sub(
    r"    if \(ref\.watch\(companionResidencyProvider\.select\(\(s\) => s\.enabled\)\)\) \{\n      ref\.watch\(petOverlayBridgeProvider\);\n    \}\n",
    "",
    text,
    count=1,
)
appdart.write_text(text, encoding="utf-8")



# Remove DSH Web, DS Bot and DSH-hosted profile sharing from the AIVink feature catalogue.
catalog = APP / "lib/ui/features/feature_catalog.dart"
text = catalog.read_text(encoding="utf-8")
text = text.replace("const _communityItems = {'forum', 'community'};", "const _communityItems = {'forum', 'community', 'ds-bot', 'share-profile', 'web'};")
catalog.write_text(text, encoding="utf-8")

# Remove the DSH Web mode and its host-side settings from the Interface page.
interface_page = APP / "lib/ui/settings/interface_page.dart"
text = interface_page.read_text(encoding="utf-8")
text = text.replace("import '../web/dsh_web_launcher.dart';\n", "")
text = text.replace("for (final m in UiMode.values)", "for (final m in UiMode.values.where((m) => m != UiMode.web))")
text = re.sub(
    r"        SettingsSection\(\n          title: l10n\.commonWeb,\n          spot: Spots\.webApp,[\s\S]*?\n        \),\n",
    "",
    text,
    count=1,
)
text = re.sub(
    r"        // The host's own: only once it has said what it keeps\.\n        if \(engine != null && namespaces.any\(engine.served\)\)\n          \.\.\.schemaFormGroups\(\[[\s\S]*?\], settings: engine\),\n",
    "",
    text,
    count=1,
)
interface_page.write_text(text, encoding="utf-8")


print("AIVink Go branding applied: package=xyz.aivink.go, dark/electric-blue defaults, AIVink logo/icon, clean About/onboarding, upstream telemetry disabled.", flush=True)
