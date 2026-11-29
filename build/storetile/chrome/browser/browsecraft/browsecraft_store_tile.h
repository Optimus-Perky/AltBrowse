// Copyright 2026 The BrowseCraft Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

// AltBrowse: the new tab page's "Web Store" shortcut opens the store the
// browser actually uses (28 Nov 2026): the organisation's store page
// (<server>/webstore/, see browsecraft_store_choice.h) or, with none, the
// Chrome Web Store. Chromium took its address from a resource string that
// ungoogled-chromium's domain substitution had made unreachable.

#ifndef CHROME_BROWSER_BROWSECRAFT_BROWSECRAFT_STORE_TILE_H_
#define CHROME_BROWSER_BROWSECRAFT_BROWSECRAFT_STORE_TILE_H_

#include <vector>

#include "url/gurl.h"

class PrefRegistrySimple;
class PrefService;

namespace user_prefs {
class PrefRegistrySyncable;
}

namespace browsecraft::store_tile {

// Profile pref: the shortcut's address this profile was last given.
inline constexpr char kTileUrlPref[] = "browsecraft.store_tile.url";
// ntp_tiles' custom shortcuts ("My shortcuts"), components/ntp_tiles/pref_names.h.
inline constexpr char kCustomLinksListPref[] = "custom_links.list";

void RegisterProfilePrefs(user_prefs::PrefRegistrySyncable* registry);
void RegisterLocalStatePrefs(PrefRegistrySimple* registry);

// The shortcut's address: the store page in use (`store_launch_url`, from
// extension_urls::GetNewWebstoreLaunchURL()).
GURL TileUrl(const GURL& store_launch_url);

// For a profile at start-up, when its shortcut is `tile`: custom shortcuts
// that still hold one of our earlier addresses for it (`dead_url`, the
// unreachable one older builds used, or the address this profile was last
// given) now hold `tile`; their titles, order and every other shortcut are
// left alone, so one the user edited or removed stays as they left it.
// Remembers `tile`. Returns how many shortcuts it changed.
int UpdateProfile(PrefService* prefs, const GURL& tile, const GURL& dead_url);

}  // namespace browsecraft::store_tile

#endif  // CHROME_BROWSER_BROWSECRAFT_BROWSECRAFT_STORE_TILE_H_
