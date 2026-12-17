#!/usr/bin/env python3
"""AltBrowse: the new tab page's "Web Store" shortcut opens the store in use, and the store follows
the AltBrowse server (28 Nov 2026: "it needs to point to whatever the setup store is").

The shortcut is TopSites' one prepopulated page (chrome/browser/history/top_sites_factory.cc): title
IDS_EXTENSION_WEB_STORE_TITLE_SHORT ("Web Store"), address from the resource IDS_WEBSTORE_URL, which
ungoogled-chromium's domain substitution made https://chrome.9oo91e.qjz9zk/webstore?hl=.. (nowhere).
Now its address is extension_urls::GetNewWebstoreLaunchURL(), the store the browser actually uses
(the same one the app menu and the extensions page already open):
  - the organisation's store page <server>/webstore/ when there is one, else
  - the Chrome Web Store (https://chromewebstore.google.com/, webstore.py).

Which store (browsecraft/browsecraft_store_choice.h), decided at start-up:
  1. policy ExtensionStoreUrl (extstore.py, as before), else
  2. policy SyncServerUrl, else
  3. the server last signed in to on chrome://browsecraft (Local State browsecraft.store.server,
     written by profile/browsecraft_account.cc; signing out of it clears it).
2 and 3 become the same --apps-gallery-url / --apps-gallery-update-url switches as 1, in
ChromeMainDelegate::PreSandboxStartup once the user data folder is known. A server signed in to
while running takes over at the next start (Chromium caches the store's addresses and reads them
across threads, so they are not swapped mid-session); the sign-in page says so.

Existing profiles: TopSites keeps its list in the profile's "Top Sites" database, and custom
shortcuts ("My shortcuts", pref custom_links.list) copy it once the user edits them. At every
start (TopSitesFactory::BuildServiceInstanceFor) a custom shortcut that still holds one of our
earlier addresses for it (the dead one, or the one this profile was last given: pref
browsecraft.store_tile.url) gets the current one; titles, order and anything the user changed stay.
The dead address is put on TopSites' list of removed tiles, so the database's copy is not shown
until history refreshes it (it can never open anything).

New files are in storetile/ next to this script. Run in the src tree after cookiedefaults.py
(prepare-source.sh's hook loop). Re-runnable; anchors are kept off the lines other hooks use.
Test: ninja -C out/Default browsecraft_store_tile_unittests (Linux tree)."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

NEW_FILES = [
    "chrome/browser/browsecraft/browsecraft_store_choice.h",
    "chrome/browser/browsecraft/browsecraft_store_tile.h",
    "chrome/browser/browsecraft/browsecraft_store_tile.cc",
    "chrome/browser/browsecraft/store_tile/BUILD.gn",
    "chrome/browser/browsecraft/store_tile/browsecraft_store_tile_unittest.cc",
    "chrome/browser/browsecraft/store_tile/browsecraft_store_tile_unittest_main.cc",
]

COOKIE_TESTS = '      "//chrome/browser/browsecraft/cookie_defaults:browsecraft_cookie_defaults_unittests",\n'

STORE_FROM_SETTINGS = r'''// AltBrowse: the organisation's extension store from policy SyncServerUrl or
// the server last signed in to (browsecraft_store_choice.h), when policy
// ExtensionStoreUrl (or --apps-gallery-url) has not set it already. Needs the
// user data folder (Local State), so it runs here, before any profile or the
// extensions client exists; child processes take the switches from here.
[[maybe_unused]] static void ApplyAltBrowseStoreFromSettings(
    base::CommandLine* command_line) {
  if (command_line->HasSwitch(extensions::switches::kAppsGalleryURL)) {
    return;
  }
  std::string sync_policy;
#if BUILDFLAG(IS_WIN)
  for (HKEY root : {HKEY_LOCAL_MACHINE, HKEY_CURRENT_USER}) {
    base::win::RegKey key(root, L"SOFTWARE\\Policies\\BrowseCraft", KEY_READ);
    std::wstring value;
    if (key.Valid() &&
        key.ReadValue(L"SyncServerUrl", &value) == ERROR_SUCCESS &&
        !value.empty()) {
      sync_policy = base::WideToUTF8(value);
      break;
    }
  }
#elif BUILDFLAG(IS_LINUX)
  base::FileEnumerator files(
      base::FilePath(FILE_PATH_LITERAL("/etc/browsecraft/policies/managed")),
      false, base::FileEnumerator::FILES, FILE_PATH_LITERAL("*.json"));
  for (base::FilePath f = files.Next(); !f.empty() && sync_policy.empty();
       f = files.Next()) {
    std::string text;
    if (!base::ReadFileToString(f, &text)) {
      continue;
    }
    std::optional<base::Value> v =
        base::JSONReader::Read(text, base::JSON_PARSE_RFC);
    if (v && v->is_dict()) {
      const std::string* s = v->GetDict().FindString("SyncServerUrl");
      if (s) {
        sync_policy = *s;
      }
    }
  }
#endif
  std::string signed_in;
  base::FilePath user_data;
  if (base::PathService::Get(chrome::DIR_USER_DATA, &user_data)) {
    std::string text;
    if (base::ReadFileToString(user_data.Append(chrome::kLocalStateFilename),
                               &text)) {
      std::optional<base::Value> v =
          base::JSONReader::Read(text, base::JSON_PARSE_RFC);
      if (v && v->is_dict()) {
        const std::string* s = v->GetDict().FindStringByDottedPath(
            browsecraft::store::kSignedInServerPref);
        if (s) {
          signed_in = *s;
        }
      }
    }
  }
  const std::string server =
      browsecraft::store::ChooseServer("", sync_policy, signed_in);
  if (server.empty()) {
    return;
  }
  command_line->AppendSwitchASCII(extensions::switches::kAppsGalleryURL,
                                  browsecraft::store::StorePageUrl(server));
  command_line->AppendSwitchASCII(::switches::kAppsGalleryUpdateURL,
                                  browsecraft::store::StoreUpdateUrl(server));
}

void ChromeMainDelegate::PreSandboxStartup() {
'''

EDITS = {
    # Before cookiedefaults.py's line, so its own pair (its line + base_perftests) stays together.
    "BUILD.gn": [
        (COOKIE_TESTS,
         '      "//chrome/browser/browsecraft/store_tile:browsecraft_store_tile_unittests",\n' + COOKIE_TESTS),
    ],
    "chrome/browser/history/BUILD.gn": [
        ('    "top_sites_factory.cc",\n',
         '    "top_sites_factory.cc",\n'
         '    "//chrome/browser/browsecraft/browsecraft_store_tile.cc",\n'
         '    "//chrome/browser/browsecraft/browsecraft_store_tile.h",\n'),
    ],
    "chrome/browser/history/top_sites_factory.cc": [
        ('#include "chrome/browser/history/top_sites_factory.h"\n',
         '#include "chrome/browser/history/top_sites_factory.h"\n\n'
         '#include "chrome/browser/browsecraft/browsecraft_store_tile.h"\n'
         '#include "extensions/common/extension_urls.h"\n'),
        ('    prepopulated_pages->push_back(history::PrepopulatedPage(\n'
         '        GURL(l10n_util::GetStringUTF8(page.url_id)),\n',
         '    // AltBrowse: the Web Store shortcut opens the store in use (the\n'
         '    // organisation\'s or the Chrome Web Store), not the resource address.\n'
         '    prepopulated_pages->push_back(history::PrepopulatedPage(\n'
         '        page.url_id == IDS_WEBSTORE_URL\n'
         '            ? browsecraft::store_tile::TileUrl(\n'
         '                  extension_urls::GetNewWebstoreLaunchURL())\n'
         '            : GURL(l10n_util::GetStringUTF8(page.url_id)),\n'),
        ('  return BuildTopSites(context, prepopulated_pages);\n}\n',
         '  scoped_refptr<history::TopSites> top_sites =\n'
         '      BuildTopSites(context, prepopulated_pages);\n'
         '  // AltBrowse: existing profiles\' custom shortcuts that still hold an\n'
         '  // earlier address of the Web Store shortcut get the current one, and the\n'
         '  // dead address older builds used is not shown from the saved list.\n'
         '  const GURL tile = browsecraft::store_tile::TileUrl(\n'
         '      extension_urls::GetNewWebstoreLaunchURL());\n'
         '  const GURL dead(l10n_util::GetStringUTF8(IDS_WEBSTORE_URL));\n'
         '  browsecraft::store_tile::UpdateProfile(\n'
         '      Profile::FromBrowserContext(context)->GetPrefs(), tile, dead);\n'
         '  if (top_sites && dead.is_valid() && dead != tile &&\n'
         '      !top_sites->IsBlocked(dead)) {\n'
         '    top_sites->AddBlockedUrl(dead);\n'
         '  }\n'
         '  return top_sites;\n}\n'),
        ('  history::TopSitesImpl::RegisterPrefs(registry);\n',
         '  history::TopSitesImpl::RegisterPrefs(registry);\n'
         '  browsecraft::store_tile::RegisterProfilePrefs(registry);  // AltBrowse\n'),
    ],
    "chrome/browser/prefs/browser_prefs.cc": [
        ('#include "components/breadcrumbs/core/breadcrumbs_status.h"\n',
         '#include "components/breadcrumbs/core/breadcrumbs_status.h"\n'
         '#include "chrome/browser/browsecraft/browsecraft_store_tile.h"  // AltBrowse\n'),
        ('  breadcrumbs::RegisterPrefs(registry);\n',
         '  breadcrumbs::RegisterPrefs(registry);\n'
         '  browsecraft::store_tile::RegisterLocalStatePrefs(registry);  // AltBrowse\n'),
    ],
    "chrome/app/chrome_main_delegate.cc": [
        ('#include "chrome/common/chrome_constants.h"\n',
         '#include "chrome/common/chrome_constants.h"\n'
         '#include "chrome/browser/browsecraft/browsecraft_store_choice.h"  // AltBrowse\n'),
        ('void ChromeMainDelegate::PreSandboxStartup() {\n', STORE_FROM_SETTINGS),
        # 160: the profile-dir block goes on (a --disable-web-security check): ours goes
        # right after InitializeUserDataDir, inside it (the browser process always needs one).
        ('  if (chrome::ProcessNeedsProfileDir(process_type)) {\n'
         '    InitializeUserDataDir(base::CommandLine::ForCurrentProcess());\n',
         '  if (chrome::ProcessNeedsProfileDir(process_type)) {\n'
         '    InitializeUserDataDir(base::CommandLine::ForCurrentProcess());\n'
         '    if (process_type.empty()) {\n'
         '      ApplyAltBrowseStoreFromSettings(base::CommandLine::ForCurrentProcess());\n'
         '    }\n'),
    ],
}


def main():
    failed = False
    for rel in NEW_FILES:
        os.makedirs(os.path.dirname(rel), exist_ok=True)
        shutil.copyfile(os.path.join(HERE, "storetile", rel), rel)
    for path, edits in EDITS.items():
        try:
            text = open(path, encoding="utf-8").read()
        except OSError as e:
            print(f"storetile.py: {path}: {e}", file=sys.stderr)
            failed = True
            continue
        for old, new in edits:
            if new in text:
                continue  # already applied
            n = text.count(old)
            if n != 1:
                print(f"storetile.py: {path}: expected one match, found {n}: {old[:70]!r}", file=sys.stderr)
                failed = True
                continue
            text = text.replace(old, new, 1)
        open(path, "w", encoding="utf-8").write(text)
    if failed:
        sys.exit(1)
    print("storetile.py: Web Store shortcut and store choice applied")


if __name__ == "__main__":
    main()
