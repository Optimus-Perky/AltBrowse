// Copyright 2026 The BrowseCraft Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

#ifndef CHROME_BROWSER_BROWSECRAFT_BROWSECRAFT_COOKIE_DEFAULTS_H_
#define CHROME_BROWSER_BROWSECRAFT_BROWSECRAFT_COOKIE_DEFAULTS_H_

class HostContentSettingsMap;
class PrefService;

namespace user_prefs {
class PrefRegistrySyncable;
}

// AltBrowse's built-in cookie exceptions. Third-party cookies stay blocked
// (ungoogled-chromium's default); a few sites that cannot keep a sign-in
// without them get the same exception a user adds in Settings > Privacy and
// security > Third-party cookies > "Allowed to use third-party cookies": a
// normal, removable user exception (not a policy). Each is added once per
// profile, existing profiles included, and never again after the user removes
// it: the profile remembers which set it has had (kAppliedPref).
//
// 1 (28 Nov 2026): YouTube. youtube.com refreshes its sign-in through Google
// accounts frames embedded in its pages (third-party there); with them blocked
// the youtube.com sign-in cookies go stale and YouTube signs the user out
// after a few days.
namespace browsecraft::cookie_defaults {

// The highest set of built-in exceptions this profile has had (0 = none).
inline constexpr char kAppliedPref[] = "browsecraft.cookie_defaults.applied";
inline constexpr int kCurrentVersion = 1;

// The site, as the settings page's "Add a site" dialog takes it. For a
// third-party cookies exception it writes primary pattern "*" and this as the
// secondary (top-level site) pattern, setting ALLOW.
inline constexpr char kYouTubeSitePattern[] = "[*.]youtube.com";

void RegisterProfilePrefs(user_prefs::PrefRegistrySyncable* registry);

// Adds the exceptions this profile has not had yet and records that it has.
// An exception the user already has for the same patterns is left as it is.
// Returns how many were added. Regular profiles only (the caller checks).
int Apply(HostContentSettingsMap* map, PrefService* prefs);

}  // namespace browsecraft::cookie_defaults

#endif  // CHROME_BROWSER_BROWSECRAFT_BROWSECRAFT_COOKIE_DEFAULTS_H_
