// AltBrowse (3 Dec 2026): two icon styles, both inside chrome.exe (the maintainer: "the bold new ones as the desktop
// icons and the current icons in the app at ship, but have them both in each app so users can decide").
//
//   Shortcuts (desktop, Start menu)       always Bold (chrome.exe's first icon; no setting)
//   Windows, taskbar, pins, jump list     pref browsecraft.icon_style.window, default Classic
//
// The window style is a Local State pref (one choice per Windows user), set in Settings > Appearance.
// Values: 0 = Classic, 1 = Bold. It is read once at startup (PreProfileInit), so every icon a run
// shows agrees; a change takes effect on restart. It needs no admin rights: only the user's own
// taskbar pins are rewritten. Platform-neutral header; the functions exist on Windows.
#ifndef CHROME_BROWSER_WIN_ALTBROWSE_ICON_STYLE_H_
#define CHROME_BROWSER_WIN_ALTBROWSE_ICON_STYLE_H_

#include <string>

class PrefRegistrySimple;
class PrefService;

namespace altbrowse {

inline constexpr char kIconStyleWindowPref[] = "browsecraft.icon_style.window";
inline constexpr int kIconStyleClassic = 0;
inline constexpr int kIconStyleBold = 1;

// Local State registration (browser_prefs.cc, Windows).
void RegisterIconStylePrefs(PrefRegistrySimple* registry);

// Reads the window style from Local State; called once, on the UI thread, before any window.
void LoadIconStyle(PrefService* local_state);

// The window style this run uses (Classic until LoadIconStyle ran). Any thread.
int WindowIconStyle();

// chrome.dll icon resource id for the window style (app_icon.cc).
int WindowIconResourceId();

// chrome.exe icon index of a style, and of the window style (jump list, taskbar).
int ExeIconIndex(int style);
int WindowExeIconIndex();

// Suffix for the profile icon id (profile-icon-follows-app-icon.patch): "-classic" or "-bold".
std::string WindowIconStyleSuffix();

// After the browser started, when the window style differs from the one last applied: points the
// user's taskbar pins of this chrome.exe at the window style's icon (one profile only; with more,
// Chromium badges them with the profile's picture through its own .ico).
void StartPinIconUpdates(PrefService* local_state);

}  // namespace altbrowse

#endif  // CHROME_BROWSER_WIN_ALTBROWSE_ICON_STYLE_H_
