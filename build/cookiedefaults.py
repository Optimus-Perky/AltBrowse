#!/usr/bin/env python3
"""AltBrowse: built-in cookie exceptions (28 Nov 2026).

Third-party cookies stay blocked by default (ungoogled-chromium's inox patch
0006-modify-default-prefs: prefs::kCookieControlsMode = kBlockThirdParty). That signs people out
of YouTube after a few days: youtube.com refreshes its own sign-in cookies through Google accounts
frames embedded in its pages (accounts.google.com / accounts.youtube.com), which are third-party
there, so the .youtube.com sign-in cookies go stale and YouTube drops the session. Google's own
sites are not affected (their cookies rotate first-party).

So every profile gets, once, the exception a user adds in Settings > Privacy and security >
Third-party cookies > "Allowed to use third-party cookies" > Add: [*.]youtube.com (stored as
primary "*", secondary "[*.]youtube.com", COOKIES = ALLOW, exactly what the settings page writes).
It is an ordinary user exception in Preferences: listed there, removable, never "managed by your
organisation". Existing profiles get it at their next start, new ones at their first; a profile
remembers it has had it (pref browsecraft.cookie_defaults.applied), so it is never added again
after the user removes it, and a user's own identical exception is left untouched.

Where: HostContentSettingsMapFactory::BuildServiceInstanceFor, after the map is built, for regular
profiles only (not incognito, guest or the system profile). New files are in cookiedefaults/ next
to this script. Run in the src tree after updatecheck.py (prepare-source.sh's hook loop). Re-runnable.
Test: ninja -C out/Default browsecraft_cookie_defaults_unittests (Linux tree)."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

NEW_FILES = [
    "chrome/browser/browsecraft/browsecraft_cookie_defaults.h",
    "chrome/browser/browsecraft/browsecraft_cookie_defaults.cc",
    "chrome/browser/browsecraft/cookie_defaults/BUILD.gn",
    "chrome/browser/browsecraft/cookie_defaults/browsecraft_cookie_defaults_unittest.cc",
    "chrome/browser/browsecraft/cookie_defaults/browsecraft_cookie_defaults_unittest_main.cc",
]

# Anchors chosen away from the lines the other hooks use to find themselves (updatecheck.py's
# base_unittests pair and browser_prefs.h include; profile.py's browser BUILD.gn pair).
EDITS = {
    "BUILD.gn": [
        ('      "//base:base_perftests",\n',
         '      "//chrome/browser/browsecraft/cookie_defaults:browsecraft_cookie_defaults_unittests",\n'
         '      "//base:base_perftests",\n'),
    ],
    "chrome/browser/content_settings/BUILD.gn": [
        ('    "cookie_settings_factory.cc",\n    "host_content_settings_map_factory.cc",\n  ]\n',
         '    "cookie_settings_factory.cc",\n    "host_content_settings_map_factory.cc",\n'
         '    "//chrome/browser/browsecraft/browsecraft_cookie_defaults.cc",\n'
         '    "//chrome/browser/browsecraft/browsecraft_cookie_defaults.h",\n  ]\n'),
    ],
    "chrome/browser/content_settings/host_content_settings_map_factory.cc": [
        ('#include "chrome/browser/content_settings/host_content_settings_map_factory.h"\n',
         '#include "chrome/browser/content_settings/host_content_settings_map_factory.h"\n\n'
         '#include "chrome/browser/browsecraft/browsecraft_cookie_defaults.h"\n'),
        ('      ProviderType::kOneTimePermissionProvider,\n'
         '      std::move(one_time_permission_provider));\n'
         '  return settings_map;\n',
         '      ProviderType::kOneTimePermissionProvider,\n'
         '      std::move(one_time_permission_provider));\n\n'
         '  // AltBrowse: built-in cookie exceptions (YouTube\'s sign-in), added once per\n'
         '  // profile as if the user had added them in Settings; removable there.\n'
         '  if (profiles::IsRegularUserProfile(profile)) {\n'
         '    browsecraft::cookie_defaults::Apply(settings_map.get(),\n'
         '                                        profile->GetPrefs());\n'
         '  }\n'
         '  return settings_map;\n'),
    ],
    "chrome/browser/prefs/browser_prefs.cc": [
        ('#include "components/content_settings/core/browser/host_content_settings_map.h"\n',
         '#include "components/content_settings/core/browser/host_content_settings_map.h"\n'
         '#include "chrome/browser/browsecraft/browsecraft_cookie_defaults.h"  // AltBrowse\n'),
        ('  HostContentSettingsMap::RegisterProfilePrefs(registry);\n',
         '  HostContentSettingsMap::RegisterProfilePrefs(registry);\n'
         '  browsecraft::cookie_defaults::RegisterProfilePrefs(registry);  // AltBrowse\n'),
    ],
}


def main():
    failed = False
    for rel in NEW_FILES:
        os.makedirs(os.path.dirname(rel), exist_ok=True)
        shutil.copyfile(os.path.join(HERE, "cookiedefaults", rel), rel)
    for path, edits in EDITS.items():
        try:
            text = open(path, encoding="utf-8").read()
        except OSError as e:
            print(f"cookiedefaults.py: {path}: {e}", file=sys.stderr)
            failed = True
            continue
        for old, new in edits:
            if new in text:
                continue  # already applied
            n = text.count(old)
            if n != 1:
                print(f"cookiedefaults.py: {path}: expected one match, found {n}: {old[:70]!r}", file=sys.stderr)
                failed = True
                continue
            text = text.replace(old, new, 1)
        open(path, "w", encoding="utf-8").write(text)
    if failed:
        sys.exit(1)
    print("cookiedefaults.py: built-in cookie exceptions (YouTube) applied")


if __name__ == "__main__":
    main()
