// Copyright 2026 The BrowseCraft Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

#include "chrome/browser/browsecraft/browsecraft_cookie_defaults.h"

#include "components/content_settings/core/browser/host_content_settings_map.h"
#include "components/content_settings/core/common/content_settings.h"
#include "components/content_settings/core/common/content_settings_pattern.h"
#include "components/content_settings/core/common/content_settings_types.h"
#include "components/pref_registry/pref_registry_syncable.h"
#include "components/prefs/pref_service.h"

namespace browsecraft::cookie_defaults {

namespace {

// Whether the user's own settings (the Preferences file) already have a cookies
// rule for exactly these patterns, whatever its value.
bool UserHasRule(const HostContentSettingsMap* map,
                 const ContentSettingsPattern& primary,
                 const ContentSettingsPattern& secondary) {
  for (const auto& rule :
       map->GetSettingsForOneType(ContentSettingsType::COOKIES)) {
    if (rule.source == content_settings::ProviderType::kPrefProvider &&
        rule.primary_pattern == primary &&
        rule.secondary_pattern == secondary) {
      return true;
    }
  }
  return false;
}

// What the settings page does when the user adds |site| under "Allowed to use
// third-party cookies" (SiteSettingsHandler::
// HandleSetCategoryPermissionForPattern with primary "*", default
// constraints). Returns whether it added one.
bool AllowThirdPartyCookiesOn(HostContentSettingsMap* map, const char* site) {
  const ContentSettingsPattern primary = ContentSettingsPattern::Wildcard();
  const ContentSettingsPattern secondary =
      ContentSettingsPattern::FromString(site);
  if (!secondary.IsValid() || UserHasRule(map, primary, secondary)) {
    return false;
  }
  map->SetContentSettingCustomScope(primary, secondary,
                                    ContentSettingsType::COOKIES,
                                    CONTENT_SETTING_ALLOW);
  return true;
}

}  // namespace

void RegisterProfilePrefs(user_prefs::PrefRegistrySyncable* registry) {
  registry->RegisterIntegerPref(kAppliedPref, 0);  // not synced
}

int Apply(HostContentSettingsMap* map, PrefService* prefs) {
  const int applied = prefs->GetInteger(kAppliedPref);
  if (applied >= kCurrentVersion) {
    return 0;
  }
  int added = 0;
  if (applied < 1 && AllowThirdPartyCookiesOn(map, kYouTubeSitePattern)) {
    ++added;
  }
  prefs->SetInteger(kAppliedPref, kCurrentVersion);
  return added;
}

}  // namespace browsecraft::cookie_defaults
