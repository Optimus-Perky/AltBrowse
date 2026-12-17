#!/usr/bin/env python3
"""AltBrowse: help links go to our own help pages (3 Dec 2026).

Chromium sends "Learn more", Help menu and similar links to Google's help centre, which domain
substitution turns into dead addresses (support.9oo91e.qjz9zk ...). This points the chosen ones
at AltBrowse's own help pages, all under SITE (one variable: change it there if the site moves):

  help home      Help menu / F1 / About, settings search, crashed tab, redirect loop, reset,
                 Memory/Energy Saver, web apps, tab groups
  managed/       chrome://management
  sync/          sync, sign-in, profiles, sync errors, encryption, "delete your data"
  passwords/     Password Manager, import, generation, leak check, autofill, passkeys
  privacy/       cookies, site settings, Do Not Track, preloading, Incognito, Safety Check,
                 USB / HID / serial / Bluetooth device choosers
  security/      the padlock panel, HTTPS-First, the root store, Safety Check's safety tools
  downloads/     blocked, insecure and interrupted downloads
  extensions/    site access, access requests, extension-controlled settings, off-store removal
  product page   #requirements, for the "unsupported operating system" bar

Two more: Settings > About's "Chromium" link goes back to the real https://www.chromium.org/ (domain
substitution masks the project's own site too), and the certificate warning's "Learn more" opens
Chromium's built-in chrome://connection-help (with the error code as #ref, which that page uses to
open the right section) in place of Google's help article. Links for Google-only features (Google
Account, Gemini, Wallet, Safe Browsing ...) are left alone.

Run in the src tree after domain substitution (prepare-source.sh's hook loop, after
accountlink.py). Re-runnable: an applied edit is skipped, a missing anchor fails the run."""
import re
import sys

SITE = "https://altholm.com"   # the one place the site's address lives
HELP = SITE + "/altbrowse/help/"
PRODUCT = SITE + "/altbrowse/"
CHROMIUM = "https://www.chromium.org/"

# chrome/common/url_constants.h: constant -> address. Every masked literal in the constant's
# definition is replaced (some have a ChromeOS variant under #if, which we never build).
CONSTANTS = {
    # help home
    "kChromeHelpViaKeyboardURL": HELP,
    "kChromeHelpViaMenuURL": HELP,
    "kChromeHelpViaWebUIURL": HELP,
    "kSettingsSearchHelpURL": HELP + "#finding-settings",
    "kCrashReasonURL": HELP + "#crashed-tab",
    "kCrashReasonFeedbackDisplayedURL": HELP + "#crashed-tab",
    "kResetProfileSettingsLearnMoreURL": HELP + "#reset",
    "kAutomaticSettingsResetLearnMoreURL": HELP + "#reset",
    "kMemorySaverModeLearnMoreUrl": HELP + "#performance",
    "kMemorySaverModeTabDiscardingHelpUrl": HELP + "#performance",
    "kDiscardRingTreatmentLearnMoreUrl": HELP + "#performance",
    "kPerformanceInterventionLearnMoreUrl": HELP + "#performance",
    "kBatterySaverModeLearnMoreUrl": HELP + "#performance",
    "kInstallDialogFlowLearnMoreURL": HELP + "#web-apps",
    "kTabGroupsLearnMoreURL": HELP + "#tab-groups",
    # managed
    "kManagedUiLearnMoreUrl": HELP + "managed/",
    # sync
    "kSyncLearnMoreURL": HELP + "sync/",
    "kSigninOnDesktopLearnMoreURL": HELP + "sync/#sign-in",
    "kSyncAndGoogleServicesLearnMoreURL": HELP + "sync/",
    "kAddNewProfileOnDesktopLearnMoreURL": HELP + "sync/#sign-in",
    "kSyncErrorsHelpURL": HELP + "sync/#errors",
    "kSyncEncryptionHelpURL": HELP + "sync/#passphrase",
    "kSyncGoogleDashboardURL": HELP + "sync/#start-again",
    # passwords and autofill
    "kPasswordManagerLearnMoreURL": HELP + "passwords/",
    "kPasswordManagerImportLearnMoreURL": HELP + "passwords/#import-export",
    "kPasswordGenerationLearnMoreURL": HELP + "passwords/#saving",
    "kPasswordCheckLearnMoreURL": HELP + "passwords/#breaches",
    "kAddressesAndPaymentMethodsLearnMoreURL": HELP + "passwords/#autofill",
    # privacy and site settings (devices merged in)
    "kCookiesSettingsHelpCenterURL": HELP + "privacy/#cookies",
    "kRelatedWebsiteSetsLearnMoreURL": HELP + "privacy/#cookies",
    "kContentSettingsExceptionsLearnMoreURL": HELP + "privacy/#site-settings",
    "kDoNotTrackLearnMoreURL": HELP + "privacy/#defaults",
    "kUniversalOptOutLearnMoreURL": HELP + "privacy/#defaults",
    "kOmniboxLearnMoreURL": HELP + "privacy/#defaults",
    "kPreloadingLearnMoreUrl": HELP + "privacy/#defaults",
    "kSafetyHubHelpCenterURL": HELP + "privacy/#defaults",
    "kIncognitoHelpCenterURL": HELP + "privacy/#incognito",
    "kChooserUsbOverviewURL": HELP + "privacy/#devices",
    "kChooserHidOverviewUrl": HELP + "privacy/#devices",
    "kChooserSerialOverviewUrl": HELP + "privacy/#devices",
    "kBluetoothAdapterOffHelpURL": HELP + "privacy/#devices",
    # connection security
    "kPageInfoHelpCenterURL": HELP + "security/#padlock",
    "kChromeRootStoreSettingsHelpCenterURL": HELP + "security/#certificates",
    "kChromeSafePageURL": HELP + "security/",
    "kSafeBrowsingUseInChromeURL": HELP + "security/#safe-browsing",
    # downloads
    "kDownloadBlockedLearnMoreURL": HELP + "downloads/#blocked",
    "kInsecureDownloadBlockingLearnMoreUrl": HELP + "downloads/#blocked",
    "kDownloadScanningLearnMoreURL": HELP + "downloads/#checks",
    "kDownloadInterruptedLearnMoreURL": HELP + "downloads/#failed",
    # extensions
    "kRemoveNonCWSExtensionURL": HELP + "extensions/#turned-off",
    "kExtensionControlledSettingLearnMoreURL": HELP + "extensions/#controlled-settings",
    # system requirements (the "unsupported operating system" bar)
    "kWindows78DeprecationURL": PRODUCT + "#requirements",
    # Settings > About: the Chromium project's own site
    "kChromiumProjectURL": CHROMIUM,
}

# Other files: (path, old text, new text). Each old text must be there exactly once.
LITERALS = [
    ("components/error_page/common/localized_error.cc",
     '"https://support.9oo91e.qjz9zk/chrome?p=rl_error"', f'"{HELP}#redirect-loop"'),
    ("components/security_interstitials/content/https_only_mode_blocking_page.cc",
     '"https://support.9oo91e.qjz9zk/chrome?p=first_mode"', f'"{HELP}security/#https-first"'),
    ("chrome/browser/ssl/ask_before_http_dialog_controller.cc",
     '"https://support.9oo91e.qjz9zk/chrome?p=first_mode"', f'"{HELP}security/#https-first"'),
    ("chrome/browser/obsolete_system/obsolete_system_linux.cc",
     '"https://support.9oo91e.qjz9zk/chrome/?p=unsupported_linux"', f'"{PRODUCT}#requirements"'),
    ("chrome/browser/extensions/permissions_url_constants.cc",
     '"https://support.9oo91e.qjz9zk/chrome?p=enable_extensions"', f'"{HELP}extensions/#site-access"'),
    ("chrome/browser/extensions/permissions_url_constants.cc",
     '"https://support.9oo91e.qjz9zk/chrome_webstore/answer/2664769"', f'"{HELP}extensions/#site-access"'),
    ("chrome/browser/resources/app_home/app_home_empty_page.html.ts",
     '"https://support.9oo91e.qjz9zk/chrome?p=install_web_apps"', f'"{HELP}#web-apps"'),
    ("chrome/browser/ui/views/webauthn/passkey_upgrade_bubble_view.cc",
     '"https://support.9oo91e.qjz9zk/chrome/?p=passkeys"', f'"{HELP}passwords/#passkeys"'),
    # The certificate warning's "Learn more": Chromium's own troubleshooting page, not Google's article.
    ("components/security_interstitials/core/ssl_error_ui.cc",
     'const char kHelpPath[] = "answer/6098869";\n',
     '// AltBrowse: "Learn more" opens chrome://connection-help (Google\'s article is masked).\n'
     'const char kConnectionHelpUrl[] = "chrome://connection-help";\n'),
    ("components/security_interstitials/core/ssl_error_ui.cc",
     ': controller_->GetBaseHelpCenterUrl().Resolve(kHelpPath))',
     ': GURL(kConnectionHelpUrl))'),
]

URL_CONSTANTS = "chrome/common/url_constants.h"
MASKED = re.compile(r'(u?)"(https?://[^"]*qjz9zk[^"]*)"')
# A masked address and the string pieces glued on after it ("https://support..." "chrome?p=...#zippy=...":
# C++ joins adjacent literals). The whole run becomes one literal; the pieces after it are Google's own
# page path and must not end up appended to ours (3 Dec 2026: three constants did).
LIT = r'"(?:[^"\\\n]|\\.)*"'
MASKED_RUN = re.compile(r'(u?)"https?://[^"]*qjz9zk[^"]*"(?:\s*' + LIT + r')*')


def definition_span(text, name):
    """(start, end) of `inline constexpr char[16_t] NAME[] = ...;`, with any #if/#else inside it."""
    m = list(re.finditer(r"^inline constexpr char(?:16_t)? " + re.escape(name) + r"\[\] =", text, re.M))
    if len(m) != 1:
        return None, len(m)
    pos = m[0].start()
    depth, seen, i = 0, False, pos
    while i < len(text):
        j = text.find("\n", i)
        j = len(text) if j < 0 else j + 1
        line = text[i:j].strip()
        if line.startswith("#if"):
            depth += 1
        elif line.startswith("#endif"):
            depth -= 1
        elif line.endswith(";") and not line.startswith("#"):
            seen = True
        i = j
        if seen and depth == 0:
            return (pos, i), 1
    return None, 1


# Constants Chromium has since removed (major they went in): skipped when absent, an error before that major.
GONE_IN = {
    "kRelatedWebsiteSetsLearnMoreURL": 160,  # the Related Website Sets settings row is gone
    "kWindows78DeprecationURL": 160,  # the Windows 7/8 notice is gone
}


def chromium_major():
    try:
        for line in open("chrome/VERSION", encoding="utf-8"):
            if line.startswith("MAJOR="):
                return int(line.split("=", 1)[1])
    except OSError:
        pass
    return 0


def edit_constants(text, failed):
    major = chromium_major()
    for name, url in CONSTANTS.items():
        span, n = definition_span(text, name)
        if span is None and n == 0 and name in GONE_IN and major >= GONE_IN[name]:
            continue  # removed upstream: nothing links to it any more
        if span is None:
            print(f"helplinks.py: {URL_CONSTANTS}: {name}: expected one definition, found {n}", file=sys.stderr)
            failed.append(name)
            continue
        block = text[span[0]:span[1]]
        left = re.compile(r'(u?)"' + re.escape(url) + r'"(?:\s*' + LIT + r')+')  # an older run's leftover pieces
        if f'"{url}"' in block and not MASKED.search(block) and not left.search(block):
            continue  # already applied
        block, fixed = left.subn(lambda m: f'{m.group(1)}"{url}"', block)
        new, count = MASKED_RUN.subn(lambda m: f'{m.group(1)}"{url}"', block)
        count += fixed
        if count == 0:
            print(f"helplinks.py: {URL_CONSTANTS}: {name}: no masked address to replace", file=sys.stderr)
            failed.append(name)
            continue
        text = text[:span[0]] + new + text[span[1]:]
    return text


def main():
    failed = []
    try:
        text = open(URL_CONSTANTS, encoding="utf-8").read()
    except OSError as e:
        print(f"helplinks.py: {URL_CONSTANTS}: {e}", file=sys.stderr)
        sys.exit(1)
    text = edit_constants(text, failed)

    files = {}
    for path, old, new in LITERALS:
        if path not in files:
            try:
                files[path] = open(path, encoding="utf-8").read()
            except OSError as e:
                print(f"helplinks.py: {path}: {e}", file=sys.stderr)
                failed.append(path)
                continue
        t = files[path]
        n = t.count(old)
        if n == 0 and new in t:
            continue  # already applied
        if n != 1:
            print(f"helplinks.py: {path}: expected one match, found {n}: {old[:70]!r}", file=sys.stderr)
            failed.append(path)
            continue
        files[path] = t.replace(old, new, 1)
    if failed:
        sys.exit(1)  # nothing written: every edit is checked first
    open(URL_CONSTANTS, "w", encoding="utf-8").write(text)
    for path, t in files.items():
        open(path, "w", encoding="utf-8").write(t)
    print(f"helplinks.py: {len(CONSTANTS)} help addresses and {len(LITERALS)} other links point at {SITE}, chromium.org and chrome://connection-help")


if __name__ == "__main__":
    main()
