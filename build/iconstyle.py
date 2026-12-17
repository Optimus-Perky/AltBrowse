#!/usr/bin/env python3
"""AltBrowse: two icon styles, both in chrome.exe, and the AltHolm brand on the About page (3 Dec 2026).

The maintainer: "The bold new ones as the desktop icons and the current icons in the app at ship, but have them both
in each app so users can decide", and both sets go inside the exe as separate icon resources (Bold first,
so Explorer shows it; Classic at another index), no loose .ico files; Properties > Change Icon lists both.

  chrome.exe   index 0 = Bold (IDR_MAINFRAME, chromium.ico), index 7 = Classic (IDR_X010_ALT_CLASSIC,
               altbrowse_classic.ico; appended, so Chromium's other indices stay where they were)
  chrome.dll   IDR_MAINFRAME = Bold, IDR_ALTBROWSE_CLASSIC (260) = Classic (window icons load from here)

Shortcuts (desktop, Start menu) always use chrome.exe's first icon = Bold (the maintainer, 3 Dec: no in-app
shortcut switch; Classic stays in the exe for Properties > Change Icon). One Local State pref, Settings >
Appearance (Windows): browsecraft.icon_style.window (default Classic: window, taskbar, the user's own taskbar
pins, jump list, tray; read once at startup, so it takes effect on restart; needs no admin rights).
The taskbar: with one profile the window's relaunch icon is chrome.exe at the window style's index (not
the per-profile "Google Profile.ico"); with more, Chromium's badged .ico, made from the window style
(profile-icon-follows-app-icon.patch's id gets a -classic / -bold suffix, so a change remakes it).

About page: "Part of AltHolm" with the AltHolm icon-only mark (parent brand), inline SVG (no new resources).

New files in iconstyle/ next to this script. Run in the src tree after accountlink.py (prepare-source.sh's
hook loop), before rebrand.sh. Re-runnable; anchors are kept off the lines other hooks use to find themselves.
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

NEW_FILES = [
    "chrome/app/altbrowse_icon_resources.h",
    "chrome/browser/win/altbrowse_icon_style.h",
    "chrome/browser/win/altbrowse_icon_style.cc",
]

INC = '#include "chrome/browser/win/altbrowse_icon_style.h"  // AltBrowse\n'
AW_SVG = open(os.path.join(HERE, "iconstyle", "altholm_mark_inline.svg"), encoding="utf-8").read().strip()

EDITS = {
    # --- the two icons in the binaries
    "chrome/app/chrome_exe.rc": [
        ('IDR_X009_OMNIBOX_EVERYWHERE ICON   "theme\\\\chromium\\\\win\\\\omnibox_everywhere.ico"\n',
         'IDR_X009_OMNIBOX_EVERYWHERE ICON   "theme\\\\chromium\\\\win\\\\omnibox_everywhere.ico"\n'
         '// AltBrowse: the Classic icon (index 7); IDR_MAINFRAME (index 0) is the Bold one.\n'
         'IDR_X010_ALT_CLASSIC    ICON       "theme\\\\chromium\\\\win\\\\altbrowse_classic.ico"\n'),
    ],
    "chrome/app/chrome_dll.rc": [
        ('#include "chrome_dll_resource.h"\n',
         '#include "chrome_dll_resource.h"\n#include "altbrowse_icon_resources.h"\n'),
        ('IDR_MAINFRAME       ICON                        "theme\\chromium\\win\\chromium.ico"\n',
         'IDR_MAINFRAME       ICON                        "theme\\chromium\\win\\chromium.ico"\n'
         # (double backslashes: in an .rc string "\\a" is an escape, the bell)
         'IDR_ALTBROWSE_CLASSIC ICON                      "theme\\\\chromium\\\\win\\\\altbrowse_classic.ico"\n'),
    ],
    "chrome/browser/win/BUILD.gn": [
        ('    "app_icon.cc",\n    "browser_util.cc",\n',
         '    "altbrowse_icon_style.cc",\n    "altbrowse_icon_style.h",\n'
         '    "app_icon.cc",\n    "browser_util.cc",\n'),
    ],
    # --- the window icon (title bar, taskbar button, tray, profile .ico) follows the window style
    "chrome/browser/win/app_icon.cc": [
        ('#include "chrome/browser/win/app_icon.h"\n',
         '#include "chrome/browser/win/app_icon.h"\n\n' + INC),
        ('  return install_static::InstallDetails::Get().app_icon_resource_id();\n',
         '  // AltBrowse: the window icon style (Settings > Appearance), Classic by default.\n'
         '  return altbrowse::WindowIconResourceId();\n'),
    ],
    "chrome/browser/win/jumplist.cc": [
        ('#include "chrome/install_static/install_util.h"\n',
         '#include "chrome/install_static/install_util.h"\n' + INC),
        ('  int icon_index = install_static::GetAppIconResourceIndex();\n',
         '  int icon_index = altbrowse::WindowExeIconIndex();  // AltBrowse\n'),
    ],
    "chrome/browser/ui/views/frame/browser_window_property_manager_win.cc": [
        ('#include "chrome/browser/profiles/profile_shortcut_manager_win.h"\n',
         '#include "chrome/browser/profiles/profile_shortcut_manager_win.h"\n'
         '#include "base/path_service.h"  // AltBrowse\n'
         '#include "chrome/browser/profiles/profile_attributes_storage.h"  // AltBrowse\n' + INC),
        ('  ui::win::SetAppDetailsForWindow(app_id, icon_path, 0, command_line_string,\n'
         '                                  pinned_name, hwnd_);\n',
         '  // AltBrowse: with one profile the taskbar shows chrome.exe\'s own icon at the window\n'
         '  // style\'s index (Settings > Appearance), not a per-profile copy of it; with more\n'
         '  // profiles Chromium\'s badged "Google Profile.ico" (made from the same style) stays.\n'
         '  int icon_index = 0;\n'
         '  if (!icon_path.empty() && profile_manager &&\n'
         '      profile_manager->GetProfileAttributesStorage().GetNumberOfProfiles() ==\n'
         '          1u &&\n'
         '      base::PathService::Get(base::FILE_EXE, &icon_path)) {\n'
         '    icon_index = altbrowse::WindowExeIconIndex();\n'
         '  }\n'
         '  ui::win::SetAppDetailsForWindow(app_id, icon_path, icon_index,\n'
         '                                  command_line_string, pinned_name, hwnd_);\n'),
    ],
    "chrome/browser/chrome_browser_main_win.cc": [
        ('#include "chrome/browser/win/browser_util.h"\n',
         '#include "chrome/browser/win/browser_util.h"\n' + INC),
        ('void ChromeBrowserMainPartsWin::PreProfileInit() {\n  ChromeBrowserMainParts::PreProfileInit();\n',
         'void ChromeBrowserMainPartsWin::PreProfileInit() {\n  ChromeBrowserMainParts::PreProfileInit();\n\n'
         '  // AltBrowse: this run\'s window icon style, before any window or profile icon.\n'
         '  altbrowse::LoadIconStyle(g_browser_process->local_state());\n'),
        ('void ChromeBrowserMainPartsWin::PostBrowserStart() {\n  ChromeBrowserMainParts::PostBrowserStart();\n',
         'void ChromeBrowserMainPartsWin::PostBrowserStart() {\n  ChromeBrowserMainParts::PostBrowserStart();\n\n'
         '  // AltBrowse: point the taskbar pins at the window icon style.\n'
         '  altbrowse::StartPinIconUpdates(g_browser_process->local_state());\n'),
    ],
    # --- prefs and the settings rows
    "chrome/browser/prefs/browser_prefs.cc": [
        ('#include <array>\n#include <optional>\n',
         INC + '\n#include <array>\n#include <optional>\n'),
        ('  registry->RegisterIntegerPref(prefs::kStartupLaunchInfobarDeclinedCount, 0);\n#endif  // BUILDFLAG(IS_WIN)\n',
         '  registry->RegisterIntegerPref(prefs::kStartupLaunchInfobarDeclinedCount, 0);\n'
         '  altbrowse::RegisterIconStylePrefs(registry);  // AltBrowse\n#endif  // BUILDFLAG(IS_WIN)\n'),
    ],
    "chrome/browser/extensions/api/settings_private/prefs_util.cc": [
        ('#include "chrome/browser/browser_process.h"\n',
         '#include "chrome/browser/browser_process.h"\n' + INC),
        ('  (*s_allowlist)[::prefs::kForegroundLaunchOnLogin] =\n      settings_api::PrefType::kBoolean;\n',
         '  (*s_allowlist)[::prefs::kForegroundLaunchOnLogin] =\n      settings_api::PrefType::kBoolean;\n'
         '  // AltBrowse: the window icon style (Local State).\n'
         '  (*s_allowlist)[altbrowse::kIconStyleWindowPref] =\n      settings_api::PrefType::kNumber;\n'),
    ],
    "chrome/browser/ui/webui/settings/settings_ui.cc": [
        ('#include "chrome/browser/ui/webui/settings/settings_ui.h"\n',
         '#include "chrome/browser/ui/webui/settings/settings_ui.h"\n\n' + INC),
        ('  AddSettingsPageUIHandler(std::make_unique<AppearanceHandler>(web_ui));\n',
         '  AddSettingsPageUIHandler(std::make_unique<AppearanceHandler>(web_ui));\n\n'
         '  // AltBrowse: the icon style row on the Appearance page (Windows).\n'
         '  html_source->AddString("altbrowseIconWindowLabel",\n'
         '                         u"Icon in windows and on the taskbar");\n'
         '  html_source->AddString("altbrowseIconWindowSubLabel",\n'
         '                         u"Takes effect when AltBrowse restarts");\n'
         '  html_source->AddString("altbrowseIconStyleBold", u"Bold");\n'
         '  html_source->AddString("altbrowseIconStyleClassic", u"Classic (globe)");\n'
         '#if BUILDFLAG(IS_WIN)\n'
         '  html_source->AddInteger("altbrowseIconWindowAtStartup",\n'
         '                          altbrowse::WindowIconStyle());\n'
         '#else\n'
         '  html_source->AddInteger("altbrowseIconWindowAtStartup", 0);\n'
         '#endif\n'),
    ],
    "chrome/browser/resources/settings/appearance_page/appearance_page.html.ts": [
        ('    <div class="cr-row">\n      <div class="flex cr-padded-text" aria-hidden="true">\n'
         '        $i18n{tabStripPosition}\n',
         '<if expr="is_win">\n'
         '    <div class="cr-row" id="altbrowseIconWindowRow">\n'
         '      <div class="flex cr-padded-text">\n'
         '        <div aria-hidden="true">$i18n{altbrowseIconWindowLabel}</div>\n'
         '        <div class="secondary">$i18n{altbrowseIconWindowSubLabel}</div>\n'
         '      </div>\n'
         '      ${this.shouldShowAltbrowseIconRestart_() ? html`\n'
         '        <cr-button id="altbrowseIconRestart"\n'
         '            @click="${this.onAltbrowseIconRestartClick_}">\n'
         '          $i18n{restart}\n'
         '        </cr-button>\n'
         '        <div class="separator"></div>\n'
         '      ` : \'\'}\n'
         '      <settings-dropdown-menu id="altbrowseIconWindow"\n'
         '          label="$i18n{altbrowseIconWindowLabel}"\n'
         '          pref-key="browsecraft.icon_style.window"\n'
         '          .menuOptions="${this.altbrowseIconStyleOptions_}">\n'
         '      </settings-dropdown-menu>\n'
         '    </div>\n'
         '</if>\n'
         '    <div class="cr-row">\n      <div class="flex cr-padded-text" aria-hidden="true">\n'
         '        $i18n{tabStripPosition}\n'),
    ],
    "chrome/browser/resources/settings/appearance_page/appearance_page.ts": [
        ("import {RelaunchMixinLit} from '../relaunch_mixin_lit.js';\n",
         "import {RelaunchMixinLit, RestartType} from '../relaunch_mixin_lit.js';\n"),
        ('      configurableSidePanels_: {type: Array},\n',
         '      configurableSidePanels_: {type: Array},\n'
         '      altbrowseIconWindowPref_: {type: Object},\n'
         '      altbrowseIconStyleOptions_: {type: Array},\n'),
        ('  protected accessor tabStripOptions_: DropdownMenuOptionList = [\n',
         '  // AltBrowse: the icon styles (values = altbrowse::kIconStyle*).\n'
         '  protected accessor altbrowseIconStyleOptions_: DropdownMenuOptionList = [\n'
         "    {value: 1, name: loadTimeData.getString('altbrowseIconStyleBold')},\n"
         "    {value: 0, name: loadTimeData.getString('altbrowseIconStyleClassic')},\n"
         '  ];\n'
         '  protected accessor altbrowseIconWindowPref_: PrefObject<number>|undefined =\n'
         '      undefined;\n\n'
         '  protected accessor tabStripOptions_: DropdownMenuOptionList = [\n'),
        ("      'webkit.webprefs.default_font_size': 'defaultFontSizePref_',\n    });\n",
         "      'webkit.webprefs.default_font_size': 'defaultFontSizePref_',\n"
         '      // <if expr="is_win">\n'
         "      'browsecraft.icon_style.window': 'altbrowseIconWindowPref_',\n"
         '      // </if>\n'
         '    });\n'),
        ('  protected onTabStripPositionSettingsControlChange_(event: Event) {\n',
         '  // AltBrowse: the window icon style changes on restart.\n'
         '  protected shouldShowAltbrowseIconRestart_(): boolean {\n'
         '    return !!this.altbrowseIconWindowPref_ &&\n'
         '        this.altbrowseIconWindowPref_.value !==\n'
         "            loadTimeData.getInteger('altbrowseIconWindowAtStartup');\n"
         '  }\n\n'
         '  protected onAltbrowseIconRestartClick_(e: Event) {\n'
         '    e.stopPropagation();\n'
         '    this.performRestart(RestartType.RESTART);\n'
         '  }\n\n'
         '  protected onTabStripPositionSettingsControlChange_(event: Event) {\n'),
    ],
    # --- About: AltHolm, the parent brand
    "chrome/browser/resources/settings/about_page/about_page.html.ts": [
        # 160: the title row sits inside ${!this.settingsRefresh2026Enabled_ ? html`...`} (2 more spaces);
        # kSettingsRefresh2026 is off by default.
        ('      <div class="product-title">$i18n{aboutProductTitle}</div>\n    </div>\n',
         '      <div class="product-title">$i18n{aboutProductTitle}</div>\n'
         '      <!-- AltBrowse: AltHolm, the parent brand -->\n'
         '      <div class="altholm-brand">\n'
         '        ' + AW_SVG + '\n'
         '        <span class="secondary">Part of AltHolm</span>\n'
         '      </div>\n    </div>\n'),
    ],
}

CSS_FILE = "chrome/browser/resources/settings/about_page/about_page.css"
CSS_RULE = ("\n/* AltBrowse: AltHolm, the parent brand */\n.altholm-brand {\n  align-items: center;\n"
            "  display: flex;\n  gap: 8px;\n  margin-inline-start: auto;\n}\n\n"
            ".altholm-mark {\n  height: 24px;\n  width: 24px;\n}\n")

# profile-icon-follows-app-icon.patch: the profile icon's id also names the window style.
PSM = "chrome/browser/profiles/profile_shortcut_manager_win.cc"
PSM_OLD = "altbrowse::kAppIconId"
PSM_NEW = "(std::string(altbrowse::kAppIconId) + altbrowse::WindowIconStyleSuffix())"


def main():
    failed = False
    for rel in NEW_FILES:
        os.makedirs(os.path.dirname(rel), exist_ok=True)
        shutil.copyfile(os.path.join(HERE, "iconstyle", rel), rel)
    for path, edits in EDITS.items():
        try:
            text = open(path, encoding="utf-8").read()
        except OSError as e:
            print(f"iconstyle.py: {path}: {e}", file=sys.stderr)
            failed = True
            continue
        for old, new in edits:
            if new in text:
                continue  # already applied
            n = text.count(old)
            if n != 1:
                print(f"iconstyle.py: {path}: expected one match, found {n}: {old[:70]!r}", file=sys.stderr)
                failed = True
                continue
            text = text.replace(old, new, 1)
        open(path, "w", encoding="utf-8").write(text)
    text = open(PSM, encoding="utf-8").read()
    if PSM_NEW not in text:
        n = text.count(PSM_OLD)
        if n != 2:
            print(f"iconstyle.py: {PSM}: expected 2 uses of {PSM_OLD}, found {n}", file=sys.stderr)
            failed = True
        else:
            text = text.replace(PSM_OLD, PSM_NEW)
            inc = '#include "chrome/browser/profiles/altbrowse_app_icon_id.h"\n'
            text = text.replace(inc, inc + INC, 1)
            open(PSM, "w", encoding="utf-8").write(text)
    css = open(CSS_FILE, encoding="utf-8").read()
    if CSS_RULE not in css:
        open(CSS_FILE, "a", encoding="utf-8").write(CSS_RULE)
    if failed:
        sys.exit(1)
    print("iconstyle.py: two icon styles + AltHolm on About applied")


if __name__ == "__main__":
    main()
