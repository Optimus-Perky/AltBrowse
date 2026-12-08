# AltBrowse icon

**© Dot Diff Lock Labs, all rights reserved.** These files are a brand asset of Dot Diff Lock Labs. They are
NOT covered by this repository's code licence (BSD-3-Clause): you may build AltBrowse from this source, but you
may not reuse the icon for anything else. A fork that is not AltBrowse should replace it.

| File | What |
|---|---|
| `AltBrowse_48.png` ... `AltBrowse_1024.png`, `AltBrowse.svg` | AltBrowse's icon from the Alt suite icon pack (1 Dec 2026), as supplied: a cream globe with "AB" on a plum tile, a faint "A" behind |
| `AltBrowse_16.png`, `AltBrowse_22.png`, `AltBrowse_24.png`, `AltBrowse_32.png` | the same icon redrawn pixel by pixel for small sizes (the pack's own small sizes are not used): the tile rebuilt from the 1024 art, the globe and "AB" drawn from measurements of it (16 px: the globe alone) |
| `AltBrowse.ico` | Windows icon: 16, 24, 32 (redrawn) and 48, 64, 128, 256 (the pack's), PNG frames |

Since 3 Dec 2026 this is the **Classic** style; the Bold one is in `../icon-bold/`. `build/branding/make-branding.sh`
puts these in Chromium's layout (product logos, the About page's logo with the name, `altbrowse_classic.ico` = chrome.exe
icon index 7 and the window icon, and the other Windows icons except `chromium.ico` and the tiles, which are Bold).
The installer (`assets/`) uses the Bold style.
