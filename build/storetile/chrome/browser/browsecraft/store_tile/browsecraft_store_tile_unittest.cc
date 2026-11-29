// Copyright 2026 The BrowseCraft Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

// AltBrowse's store choice and "Web Store" shortcut:
//   ninja -C out/Default browsecraft_store_tile_unittests

#include <memory>
#include <string>

#include "base/values.h"
#include "chrome/browser/browsecraft/browsecraft_store_choice.h"
#include "chrome/browser/browsecraft/browsecraft_store_tile.h"
#include "components/pref_registry/pref_registry_syncable.h"
#include "components/prefs/in_memory_pref_store.h"
#include "components/prefs/pref_service.h"
#include "components/prefs/pref_service_factory.h"
#include "testing/gtest/include/gtest/gtest.h"
#include "url/gurl.h"

namespace browsecraft {
namespace {

constexpr char kOrg[] = "http://altbrowse.example.org:8295";
constexpr char kOrgPage[] = "http://altbrowse.example.org:8295/webstore/";
// The Chrome Web Store page (webstore.py's kNewChromeWebstoreBaseURL), what
// extension_urls::GetNewWebstoreLaunchURL() gives with no store switch.
constexpr char kGoogleStore[] = "https://chromewebstore.google.com/";
// What older builds' shortcut held: IDS_WEBSTORE_URL after domain substitution.
constexpr char kDead[] = "https://chrome.9oo91e.qjz9zk/webstore?hl=en-GB";

// The tile for a start-up with these settings, as the browser makes it:
// ChooseServer -> the store switch (or none) -> the launch URL -> TileUrl.
GURL TileFor(std::string_view ext, std::string_view sync,
             std::string_view signed_in) {
  const std::string server = store::ChooseServer(ext, sync, signed_in);
  return store_tile::TileUrl(
      GURL(server.empty() ? kGoogleStore : store::StorePageUrl(server)));
}

TEST(StoreChoiceTest, PolicySetGivesTheOrganisationsStore) {
  EXPECT_EQ(GURL(kOrgPage), TileFor(kOrg, "", ""));
  EXPECT_EQ(GURL(kOrgPage), TileFor("", kOrg, ""));
  EXPECT_EQ(std::string(kOrg) + "/service/update2/crx",
            store::StoreUpdateUrl(store::ChooseServer(kOrg, "", "")));
}

TEST(StoreChoiceTest, NothingSetGivesTheChromeWebStore) {
  EXPECT_EQ("", store::ChooseServer("", "", ""));
  EXPECT_EQ(GURL(kGoogleStore), TileFor("", "", ""));
}

TEST(StoreChoiceTest, SignedInServerWhenNoPolicy) {
  EXPECT_EQ(GURL("https://sync.example.home/webstore/"),
            TileFor("", "", "https://sync.example.home"));
}

TEST(StoreChoiceTest, OrderExtensionStoreThenSyncServerThenSignIn) {
  EXPECT_EQ("https://a.example", store::ChooseServer("https://a.example",
                                                     "https://b.example",
                                                     "https://c.example"));
  EXPECT_EQ("https://b.example",
            store::ChooseServer("", "https://b.example", "https://c.example"));
  EXPECT_EQ("https://c.example",
            store::ChooseServer("", "", "https://c.example"));
}

TEST(StoreChoiceTest, AddressesNormalisedLikeTheSignInPage) {
  EXPECT_EQ(kOrg, store::ChooseServer(std::string(kOrg) + "//", "", ""));
  EXPECT_EQ("https://sync.example.home",
            store::ChooseServer(" sync.example.home/ ", "", ""));
  // Not http(s): skipped, the next one counts.
  EXPECT_EQ("https://c.example",
            store::ChooseServer("ftp://a.example", "   ", "https://c.example"));
  EXPECT_EQ("", store::ChooseServer("https://", "http:///", ""));
}

class StoreTileTest : public testing::Test {
 protected:
  void SetUp() override {
    auto registry = base::MakeRefCounted<user_prefs::PrefRegistrySyncable>();
    store_tile::RegisterProfilePrefs(registry.get());
    registry->RegisterListPref(store_tile::kCustomLinksListPref);
    PrefServiceFactory factory;
    factory.set_user_prefs(base::MakeRefCounted<InMemoryPrefStore>());
    prefs_ = factory.Create(registry);
  }
  static base::DictValue Link(const std::string& url, const std::string& title) {
    base::DictValue d;
    d.Set("url", url);
    d.Set("title", title);
    d.Set("isMostVisited", false);
    return d;
  }
  void SetLinks(std::initializer_list<std::pair<std::string, std::string>> l) {
    base::ListValue list;
    for (const auto& [url, title] : l) {
      list.Append(Link(url, title));
    }
    prefs_->SetList(store_tile::kCustomLinksListPref, std::move(list));
  }
  std::string UrlAt(size_t i) {
    return *prefs_->GetList(store_tile::kCustomLinksListPref)[i]
                .GetDict()
                .FindString("url");
  }
  std::string TitleAt(size_t i) {
    return *prefs_->GetList(store_tile::kCustomLinksListPref)[i]
                .GetDict()
                .FindString("title");
  }
  std::unique_ptr<PrefService> prefs_;
};

TEST_F(StoreTileTest, ExistingShortcutWithTheDeadAddressNowOpensTheStore) {
  SetLinks({{"https://news.example/", "News"},
            {kDead, "Web Store"},
            {"https://mail.example/", "Mail"}});
  EXPECT_EQ(1, store_tile::UpdateProfile(prefs_.get(), GURL(kOrgPage),
                                         GURL(kDead)));
  EXPECT_EQ(kOrgPage, UrlAt(1));
  EXPECT_EQ("Web Store", TitleAt(1));
  EXPECT_EQ("https://news.example/", UrlAt(0));
  EXPECT_EQ("https://mail.example/", UrlAt(2));
  EXPECT_EQ(kOrgPage, prefs_->GetString(store_tile::kTileUrlPref));
  // Next start: nothing more to do.
  EXPECT_EQ(0, store_tile::UpdateProfile(prefs_.get(), GURL(kOrgPage),
                                         GURL(kDead)));
  EXPECT_EQ(3u, prefs_->GetList(store_tile::kCustomLinksListPref).size());
}

TEST_F(StoreTileTest, NoPolicyTheDeadShortcutOpensTheChromeWebStore) {
  SetLinks({{kDead, "Web Store"}});
  EXPECT_EQ(1, store_tile::UpdateProfile(prefs_.get(), GURL(kGoogleStore),
                                         GURL(kDead)));
  EXPECT_EQ(kGoogleStore, UrlAt(0));
}

TEST_F(StoreTileTest, StoreChangesLaterTheShortcutFollows) {
  SetLinks({{kDead, "Web Store"}});
  store_tile::UpdateProfile(prefs_.get(), GURL(kGoogleStore), GURL(kDead));
  // Signed in to a server (next start), then the organisation's policy.
  EXPECT_EQ(1, store_tile::UpdateProfile(
                   prefs_.get(), GURL("https://sync.example.home/webstore/"),
                   GURL(kDead)));
  EXPECT_EQ("https://sync.example.home/webstore/", UrlAt(0));
  EXPECT_EQ(1, store_tile::UpdateProfile(prefs_.get(), GURL(kOrgPage),
                                         GURL(kDead)));
  EXPECT_EQ(kOrgPage, UrlAt(0));
}

TEST_F(StoreTileTest, ShortcutTheUserEditedOrRemovedIsLeftAlone) {
  SetLinks({{kDead, "Web Store"}});
  store_tile::UpdateProfile(prefs_.get(), GURL(kGoogleStore), GURL(kDead));
  // The user points it somewhere of their own; then the store changes.
  SetLinks({{"https://addons.example/", "Web Store"}});
  EXPECT_EQ(0, store_tile::UpdateProfile(prefs_.get(), GURL(kOrgPage),
                                         GURL(kDead)));
  EXPECT_EQ("https://addons.example/", UrlAt(0));
  // Removed: not added back.
  SetLinks({{"https://news.example/", "News"}});
  EXPECT_EQ(0, store_tile::UpdateProfile(prefs_.get(), GURL(kGoogleStore),
                                         GURL(kDead)));
  EXPECT_EQ(1u, prefs_->GetList(store_tile::kCustomLinksListPref).size());
  EXPECT_EQ("https://news.example/", UrlAt(0));
}

TEST_F(StoreTileTest, NoCustomShortcutsJustRemembersTheTile) {
  EXPECT_EQ(0, store_tile::UpdateProfile(prefs_.get(), GURL(kOrgPage),
                                         GURL(kDead)));
  EXPECT_TRUE(prefs_->GetList(store_tile::kCustomLinksListPref).empty());
  EXPECT_EQ(kOrgPage, prefs_->GetString(store_tile::kTileUrlPref));
}

}  // namespace
}  // namespace browsecraft
