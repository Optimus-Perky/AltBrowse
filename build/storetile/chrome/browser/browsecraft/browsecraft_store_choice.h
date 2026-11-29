// Copyright 2026 The BrowseCraft Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

// AltBrowse: which extension store the browser uses (28 Nov 2026). Header-only
// and plain strings, so chrome_main_delegate.cc (before anything else is set
// up) and the unit test share exactly this code.
//
// The organisation's store is an AltBrowse server's /webstore. In order:
//   1. policy ExtensionStoreUrl       (extstore.py applies it, earlier)
//   2. policy SyncServerUrl
//   3. the server last signed in to   (Local State browsecraft.store.server,
//                                      written by a sign-in on chrome://browsecraft)
// None: the Chrome Web Store, as before. The choice is made at start-up and
// holds until the browser restarts (Chromium caches the store's addresses).

#ifndef CHROME_BROWSER_BROWSECRAFT_BROWSECRAFT_STORE_CHOICE_H_
#define CHROME_BROWSER_BROWSECRAFT_BROWSECRAFT_STORE_CHOICE_H_

#include <string>
#include <string_view>

namespace browsecraft::store {

// Local State: the server a profile last signed in to (no "/sync").
inline constexpr char kSignedInServerPref[] = "browsecraft.store.server";

// A server address as the sign-in page keeps it: trimmed, no trailing
// slashes, https:// when no scheme is given. Empty if it is not http(s).
inline std::string NormaliseServer(std::string_view in) {
  std::string s(in);
  const char* ws = " \t\r\n";
  s.erase(0, s.find_first_not_of(ws));
  s.erase(s.find_last_not_of(ws) + 1);
  if (s.empty()) {
    return std::string();
  }
  if (s.find("://") == std::string::npos) {
    s = "https://" + s;
  }
  if (s.rfind("http://", 0) != 0 && s.rfind("https://", 0) != 0) {
    return std::string();
  }
  const size_t host = s.find("://") + 3;
  while (s.size() > host && s.back() == '/') {
    s.pop_back();
  }
  if (s.size() == host || s[host] == '/') {
    return std::string();  // no host
  }
  return s;
}

// The store's server: the first of the three that is set and valid.
inline std::string ChooseServer(std::string_view extension_store_policy,
                                std::string_view sync_server_policy,
                                std::string_view signed_in_server) {
  for (std::string_view v :
       {extension_store_policy, sync_server_policy, signed_in_server}) {
    std::string s = NormaliseServer(v);
    if (!s.empty()) {
      return s;
    }
  }
  return std::string();
}

// Chromium's switches for that store (the same as extstore.py's).
// With the slash: Chromium resolves "category/extensions" against it.
inline std::string StorePageUrl(const std::string& server) {
  return server + "/webstore/";
}
inline std::string StoreUpdateUrl(const std::string& server) {
  return server + "/service/update2/crx";
}

}  // namespace browsecraft::store

#endif  // CHROME_BROWSER_BROWSECRAFT_BROWSECRAFT_STORE_CHOICE_H_
