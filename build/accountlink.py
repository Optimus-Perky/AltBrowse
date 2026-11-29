#!/usr/bin/env python3
"""AltBrowse: "Manage account" in the profile menu (28 Nov 2026: "there doesn't seem to be a way
to check your account details or reset your password for AltBrowse").

Signed in to an AltBrowse server, the profile menu gets "Manage account" (with the other feature
buttons, where Chrome has "Manage your Google Account", which ungoogled-chromium never shows). It
calls browsecraft::OpenAccountPage (profile/browsecraft_account.cc): the server's /account page,
opened signed in through a one-time address the server gives for the device's own token (POST
/api/account/link); never a password in an address. chrome://browsecraft has the same button.

Anchors are kept off the lines profile.py uses (its Sign in block and its OnEditProfileButtonClicked
pair). Run in the src tree after profile.py (prepare-source.sh's hook loop, after storetile.py).
Re-runnable."""
import sys

EDITS = {
    "chrome/browser/ui/views/profiles/profile_menu_view.h": [
        ("  void OnEditProfileButtonClicked();\n",
         "  // AltBrowse: the account page on the user's AltBrowse server.\n"
         "  void OnAltBrowseManageAccountClicked();\n"
         "  void OnEditProfileButtonClicked();\n"),
    ],
    "chrome/browser/ui/views/profiles/profile_menu_view.cc": [
        ("  MaybeBuildManageGoogleAccountButton();\n  BuildCustomizeProfileButton();\n",
         "  MaybeBuildManageGoogleAccountButton();\n"
         "  // AltBrowse: the account on the user's AltBrowse server.\n"
         "  if (browsecraft::IsSignedIn(&profile())) {\n"
         "    AddFeatureButton(\n"
         "        u\"Manage account\",\n"
         "        base::BindRepeating(&ProfileMenuView::OnAltBrowseManageAccountClicked,\n"
         "                            base::Unretained(this)),\n"
         "        features::IsRoundedIconsEnabled() ? vector_icons::kTuneIcon\n"
         "                                          : vector_icons::kFilterOldIcon);\n"
         "  }\n"
         "  BuildCustomizeProfileButton();\n"),
        ("void ProfileMenuView::OnManageGoogleAccountButtonClicked() {\n",
         "void ProfileMenuView::OnAltBrowseManageAccountClicked() {\n"
         "  OnActionableItemClicked(ActionableItem::kManageGoogleAccountButton);\n"
         "  if (!perform_menu_actions()) {\n"
         "    return;\n"
         "  }\n"
         "  browsecraft::OpenAccountPage(&profile());\n"
         "}\n\n"
         "void ProfileMenuView::OnManageGoogleAccountButtonClicked() {\n"),
    ],
}


def main():
    failed = False
    for path, edits in EDITS.items():
        try:
            text = open(path, encoding="utf-8").read()
        except OSError as e:
            print(f"accountlink.py: {path}: {e}", file=sys.stderr)
            failed = True
            continue
        for old, new in edits:
            if new in text:
                continue  # already applied
            n = text.count(old)
            if n != 1:
                print(f"accountlink.py: {path}: expected one match, found {n}: {old[:70]!r}", file=sys.stderr)
                failed = True
                continue
            text = text.replace(old, new, 1)
        if not failed:
            open(path, "w", encoding="utf-8").write(text)
    if failed:
        sys.exit(1)
    print("accountlink.py: Manage account applied")


if __name__ == "__main__":
    main()
