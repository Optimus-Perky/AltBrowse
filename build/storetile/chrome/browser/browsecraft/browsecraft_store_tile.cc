// Copyright 2026 The BrowseCraft Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

#include "chrome/browser/browsecraft/browsecraft_store_tile.h"

#include <string>

#include "base/logging.h"
#include "base/values.h"
#include "chrome/browser/browsecraft/browsecraft_store_choice.h"
#include "components/pref_registry/pref_registry_syncable.h"
#include "components/prefs/pref_registry_simple.h"
#include "components/prefs/pref_service.h"
#include "components/prefs/scoped_user_pref_update.h"

namespace browsecraft::store_tile {

void RegisterProfilePrefs(user_prefs::PrefRegistrySyncable* registry) {
  // Not synced: another PC may use another store.
  registry->RegisterStringPref(kTileUrlPref, std::string());
}

void RegisterLocalStatePrefs(PrefRegistrySimple* registry) {
  registry->RegisterStringPref(browsecraft::store::kSignedInServerPref,
                               std::string());
}

GURL TileUrl(const GURL& store_launch_url) {
  return store_launch_url;
}

int UpdateProfile(PrefService* prefs, const GURL& tile, const GURL& dead_url) {
  if (!tile.is_valid()) {
    return 0;
  }
  const GURL last(prefs->GetString(kTileUrlPref));
  auto is_old = [&](const GURL& url) {
    return url.is_valid() && url != tile &&
           (url == dead_url || (last.is_valid() && url == last));
  };
  int changed = 0;
  if (prefs->FindPreference(kCustomLinksListPref)) {
    bool any = false;
    for (const base::Value& link : prefs->GetList(kCustomLinksListPref)) {
      const std::string* url =
          link.is_dict() ? link.GetDict().FindString("url") : nullptr;
      if (url && is_old(GURL(*url))) {
        any = true;
        break;
      }
    }
    if (any) {
      ScopedListPrefUpdate update(prefs, kCustomLinksListPref);
      for (base::Value& link : update.Get()) {
        if (!link.is_dict()) {
          continue;
        }
        const std::string* url = link.GetDict().FindString("url");
        if (url && is_old(GURL(*url))) {
          link.GetDict().Set("url", tile.spec());
          ++changed;
        }
      }
    }
  }
  if (last != tile) {
    prefs->SetString(kTileUrlPref, tile.spec());
  }
  if (changed) {
    VLOG(1) << "AltBrowse: " << changed
            << " Web Store shortcut(s) now open " << tile.spec();
  }
  return changed;
}

}  // namespace browsecraft::store_tile
