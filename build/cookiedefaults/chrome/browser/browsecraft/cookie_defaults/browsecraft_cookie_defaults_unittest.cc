// Copyright 2026 The BrowseCraft Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

// AltBrowse's built-in cookie exceptions on a real HostContentSettingsMap and
// CookieSettings (the code the browser uses to decide), over a profile's prefs:
//   ninja -C out/Default browsecraft_cookie_defaults_unittests

#include <memory>
#include <optional>
#include <set>
#include <string>

#include "base/memory/scoped_refptr.h"
#include "base/memory/scoped_refptr.h"
#include "base/strings/string_number_conversions.h"
#include "base/threading/platform_thread.h"
#include "base/time/time.h"
#include "base/values.h"
#include "chrome/browser/browsecraft/browsecraft_cookie_defaults.h"
#include "components/content_settings/core/browser/content_settings_registry.h"
#include "components/content_settings/core/browser/cookie_settings.h"
#include "components/content_settings/core/browser/host_content_settings_map.h"
#include "components/content_settings/core/browser/website_settings_registry.h"
#include "components/content_settings/core/common/content_settings.h"
#include "components/content_settings/core/common/content_settings_pattern.h"
#include "components/content_settings/core/common/pref_names.h"
#include "components/privacy_sandbox/privacy_sandbox_prefs.h"
#include "components/pref_registry/pref_registry_syncable.h"
#include "components/prefs/in_memory_pref_store.h"
#include "components/prefs/pref_service.h"
#include "components/prefs/pref_service_factory.h"
#include "net/base/schemeful_site.h"
#include "net/cookies/cookie_setting_override.h"
#include "net/cookies/site_for_cookies.h"
#include "testing/gtest/include/gtest/gtest.h"
#include "url/gurl.h"
#include "url/origin.h"

namespace browsecraft::cookie_defaults {
namespace {

// Where Google's sign-in frames load from, inside youtube.com pages.
constexpr char kAccounts[] = "https://accounts.google.com/RotateCookiesPage";
constexpr char kAccountsYouTube[] = "https://accounts.youtube.com/accounts/";

// One profile: its prefs (the Preferences file) and, while "running", the map
// and cookie settings the browser builds on them.
class TestProfile {
 public:
  TestProfile() {
    auto registry = base::MakeRefCounted<user_prefs::PrefRegistrySyncable>();
    content_settings::CookieSettings::RegisterProfilePrefs(registry.get());
    HostContentSettingsMap::RegisterProfilePrefs(registry.get());
    privacy_sandbox::RegisterProfilePrefs(registry.get());
    RegisterProfilePrefs(registry.get());
    PrefServiceFactory factory;
    factory.set_user_prefs(base::MakeRefCounted<InMemoryPrefStore>());
    prefs_owner_ = factory.Create(registry);
    Start();
  }
  ~TestProfile() { Stop(); }

  void Start() {
    map_ = new HostContentSettingsMap(prefs_owner_.get(), /*is_off_the_record=*/false,
                                      /*store_last_modified=*/true,
                                      /*restore_session=*/false,
                                      /*should_record_metrics=*/false);
    cookies_ = new content_settings::CookieSettings(
        map_.get(), prefs_owner_.get(), /*is_incognito=*/false,
        content_settings::CookieSettings::NoFedCmSharingPermissionsCallback(),
        "chrome-extension");
  }
  void Stop() {
    if (!map_) {
      return;
    }
    cookies_->ShutdownOnUIThread();
    map_->ShutdownOnUIThread();
    cookies_.reset();
    map_.reset();
  }
  void Restart() {
    Stop();
    Start();
  }

  // What the browser does when it builds this profile's map.
  int Apply() { return cookie_defaults::Apply(map_.get(), prefs_owner_.get()); }

  // What the settings page does: "Add a site" under "Allowed to use
  // third-party cookies" (primary "*", the site as secondary), and the
  // list's remove button (the same patterns, DEFAULT).
  void UserAdds(const std::string& site) {
    map_->SetContentSettingCustomScope(
        ContentSettingsPattern::FromString("*"),
        ContentSettingsPattern::FromString(site), ContentSettingsType::COOKIES,
        CONTENT_SETTING_ALLOW);
  }
  void UserRemoves(const std::string& site) {
    map_->SetContentSettingCustomScope(
        ContentSettingsPattern::FromString("*"),
        ContentSettingsPattern::FromString(site), ContentSettingsType::COOKIES,
        CONTENT_SETTING_DEFAULT);
  }

  // The user's cookies rules (Preferences), as "primary,secondary=setting".
  std::set<std::string> UserRules() const {
    std::set<std::string> out;
    for (const auto& r :
         map_->GetSettingsForOneType(ContentSettingsType::COOKIES)) {
      if (r.source == content_settings::ProviderType::kPrefProvider) {
        out.insert(r.primary_pattern.ToString() + "," +
                   r.secondary_pattern.ToString() + "=" +
                   base::NumberToString(r.setting_value.GetInt()));
      }
    }
    return out;
  }

  // The raw entry in the Preferences file, as the settings page reads it back.
  const base::DictValue* StoredEntry(const std::string& key) const {
    const std::string& pref = content_settings::WebsiteSettingsRegistry::
                                  GetInstance()
                                      ->Get(ContentSettingsType::COOKIES)
                                      ->pref_name();
    return prefs_owner_->GetDict(pref).FindDict(key);
  }

  // May |embedded| (an iframe or request) use its cookies on a page whose
  // top-level site is |top|? A cross-site frame has no site-for-cookies.
  bool Allowed(const std::string& embedded, const std::string& top) const {
    const GURL url(embedded);
    const GURL top_url(top);
    const bool same_site = net::SchemefulSite(url) == net::SchemefulSite(top_url);
    return cookies_->IsFullCookieAccessAllowed(
        url,
        same_site ? net::SiteForCookies::FromUrl(top_url)
                  : net::SiteForCookies(),
        url::Origin::Create(top_url), net::CookieSettingOverrides(),
        /*cookie_partition_key=*/std::nullopt);
  }

  PrefService& prefs() { return *prefs_owner_; }
  HostContentSettingsMap* map() { return map_.get(); }

 private:
  std::unique_ptr<PrefService> prefs_owner_;
  scoped_refptr<HostContentSettingsMap> map_;
  scoped_refptr<content_settings::CookieSettings> cookies_;
};

class CookieDefaultsTest : public testing::Test {
 protected:
  void SetUp() override {
    content_settings::ContentSettingsRegistry::GetInstance()->ResetForTest();
  }
};

const char kYouTubeRule[] = "*,[*.]youtube.com=1";

TEST_F(CookieDefaultsTest, InoxDefaultKeptAndYouTubeBlockedBefore) {
  TestProfile p;
  // The control: what ungoogled-chromium's inox patch gives and the bug.
  EXPECT_EQ(p.prefs().GetInteger(prefs::kCookieControlsMode),
            static_cast<int>(
                content_settings::CookieControlsMode::kBlockThirdParty));
  EXPECT_TRUE(p.UserRules().empty());
  EXPECT_FALSE(p.Allowed(kAccounts, "https://www.youtube.com/"));
  EXPECT_FALSE(p.Allowed(kAccounts, "https://example.com/"));
  EXPECT_TRUE(p.Allowed("https://www.youtube.com/", "https://www.youtube.com/"));
  EXPECT_EQ(p.prefs().GetInteger(kAppliedPref), 0);
}

TEST_F(CookieDefaultsTest, AddsTheYouTubeExceptionOnce) {
  TestProfile p;
  EXPECT_EQ(p.Apply(), 1);
  EXPECT_EQ(p.UserRules(), std::set<std::string>{kYouTubeRule});
  EXPECT_EQ(p.prefs().GetInteger(kAppliedPref), kCurrentVersion);
  // A user exception (Preferences), not a policy.
  EXPECT_TRUE(p.prefs().GetUserPrefValue(
      content_settings::WebsiteSettingsRegistry::GetInstance()
          ->Get(ContentSettingsType::COOKIES)
          ->pref_name()));
  // Google's sign-in frames on YouTube now get their cookies, on every
  // youtube.com host.
  EXPECT_TRUE(p.Allowed(kAccounts, "https://www.youtube.com/"));
  EXPECT_TRUE(p.Allowed(kAccounts, "https://m.youtube.com/watch?v=x"));
  EXPECT_TRUE(p.Allowed(kAccounts, "https://youtube.com/"));
  EXPECT_TRUE(p.Allowed(kAccountsYouTube, "https://www.youtube.com/"));
  // Again (every start): nothing more.
  EXPECT_EQ(p.Apply(), 0);
  p.Restart();
  EXPECT_EQ(p.Apply(), 0);
  EXPECT_EQ(p.UserRules(), std::set<std::string>{kYouTubeRule});
}

TEST_F(CookieDefaultsTest, OtherSitesStillBlocked) {
  TestProfile p;
  EXPECT_EQ(p.Apply(), 1);
  EXPECT_FALSE(p.Allowed(kAccounts, "https://example.com/"));
  EXPECT_FALSE(p.Allowed("https://ads.example.net/", "https://news.example/"));
  // YouTube embedded on another site is that site's third party: still blocked.
  EXPECT_FALSE(p.Allowed("https://www.youtube.com/embed/x", "https://example.com/"));
  // A look-alike top-level site is not youtube.com.
  EXPECT_FALSE(p.Allowed(kAccounts, "https://notyoutube.com/"));
  EXPECT_FALSE(p.Allowed(kAccounts, "https://youtube.com.example/"));
  // First-party cookies everywhere as before.
  EXPECT_TRUE(p.Allowed("https://example.com/", "https://example.com/"));
  EXPECT_EQ(p.prefs().GetInteger(prefs::kCookieControlsMode),
            static_cast<int>(
                content_settings::CookieControlsMode::kBlockThirdParty));
}

TEST_F(CookieDefaultsTest, NotAddedAgainAfterTheUserRemovesIt) {
  TestProfile p;
  EXPECT_EQ(p.Apply(), 1);
  p.UserRemoves(kYouTubeSitePattern);
  EXPECT_TRUE(p.UserRules().empty());
  p.Restart();
  EXPECT_EQ(p.Apply(), 0);
  p.Restart();
  EXPECT_EQ(p.Apply(), 0);
  EXPECT_TRUE(p.UserRules().empty());
  EXPECT_FALSE(p.Allowed(kAccounts, "https://www.youtube.com/"));
}

TEST_F(CookieDefaultsTest, ExistingProfileWithTheUsersOwnException) {
  // Purple, 28 Nov 2026: the user added [*.]youtube.com by hand before the
  // update. It is left exactly as it was (not rewritten).
  TestProfile p;
  p.UserAdds(kYouTubeSitePattern);
  const base::DictValue* before = p.StoredEntry("*,[*.]youtube.com");
  ASSERT_TRUE(before);
  const base::DictValue was = before->Clone();
  base::PlatformThread::Sleep(base::Milliseconds(5));  // a rewrite would show
  p.Restart();
  EXPECT_EQ(p.Apply(), 0);
  EXPECT_EQ(p.UserRules(), std::set<std::string>{kYouTubeRule});
  ASSERT_TRUE(p.StoredEntry("*,[*.]youtube.com"));
  EXPECT_EQ(*p.StoredEntry("*,[*.]youtube.com"), was);
  EXPECT_EQ(p.prefs().GetInteger(kAppliedPref), kCurrentVersion);
}

TEST_F(CookieDefaultsTest, OtherExceptionsUntouched) {
  TestProfile p;
  p.UserAdds("[*.]example.org");
  p.map()->SetContentSettingCustomScope(
      ContentSettingsPattern::FromString("[*.]tracker.example"),
      ContentSettingsPattern::Wildcard(), ContentSettingsType::COOKIES,
      CONTENT_SETTING_BLOCK);
  p.Restart();
  EXPECT_EQ(p.Apply(), 1);
  EXPECT_EQ(p.UserRules(),
            (std::set<std::string>{"*,[*.]example.org=1",
                                   "[*.]tracker.example,*=2", kYouTubeRule}));
}

TEST_F(CookieDefaultsTest, StoredExactlyAsTheSettingsPageStoresIt) {
  TestProfile ours, users;
  EXPECT_EQ(ours.Apply(), 1);
  users.UserAdds(kYouTubeSitePattern);
  const base::DictValue* a = ours.StoredEntry("*,[*.]youtube.com");
  const base::DictValue* b = users.StoredEntry("*,[*.]youtube.com");
  ASSERT_TRUE(a);
  ASSERT_TRUE(b);
  std::set<std::string> ka, kb;
  for (const auto [k, v] : *a) {
    ka.insert(k);
  }
  for (const auto [k, v] : *b) {
    kb.insert(k);
  }
  EXPECT_EQ(ka, kb);
  EXPECT_EQ(a->FindInt("setting"), b->FindInt("setting"));
  EXPECT_EQ(a->FindInt("setting"), std::optional<int>(CONTENT_SETTING_ALLOW));
  // Everything but the time it was made.
  base::DictValue ca = a->Clone(), cb = b->Clone();
  ca.Remove("last_modified");
  cb.Remove("last_modified");
  EXPECT_EQ(ca, cb);
}

}  // namespace
}  // namespace browsecraft::cookie_defaults
