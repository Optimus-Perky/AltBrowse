// AltBrowse (3 Dec 2026): the second app icon. chrome.exe and chrome.dll both carry the two styles:
// IDR_MAINFRAME = Bold (the exe's first icon, so Explorer shows it and the installer's shortcuts
// use it), and this one = Classic (the plum globe). build/iconstyle.py, build/branding/make-branding.sh.
#ifndef CHROME_APP_ALTBROWSE_ICON_RESOURCES_H_
#define CHROME_APP_ALTBROWSE_ICON_RESOURCES_H_

// chrome.dll: numeric icon id of the Classic icon (IDR_MAINFRAME is 101).
#define IDR_ALTBROWSE_CLASSIC 260

// chrome.exe: icon index of the Classic icon. chrome.exe's icons are named resources, ordered by
// name: IDR_MAINFRAME 0, IDR_X001_APP_LIST 1, X003 2, X006 3, X007 4, X008 5, X009 6, X010 7.
#define ALTBROWSE_CLASSIC_EXE_ICON_INDEX 7

#endif  // CHROME_APP_ALTBROWSE_ICON_RESOURCES_H_
