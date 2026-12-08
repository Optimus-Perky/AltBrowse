#!/bin/bash
# The Linux tarball, altbrowse-<chromium>-v<version>-linux-x64.tar.xz, from a built Linux tree
# (browsecraft-... before the rename to AltBrowse, 20 Nov 2026).
#   package.sh <linux src> <out dir> <chromium version> <version>
# Runs in chromium-builder. File list from ungoogled-chromium-portablelinux package.sh
# (156.0.8078.79-1); no AppImage. install-desktop-entry.sh adds a menu entry for the user.
set -euo pipefail
SRC=$1; OUTDIR=$2; CHROMIUM=$3; VER=$4
O=$SRC/out/Default
N=altbrowse-$CHROMIUM-v$VER-linux-x64
R=$OUTDIR/$N
rm -rf "$R" && mkdir -p "$R"
missing=0
for f in chrome chrome_100_percent.pak chrome_200_percent.pak chrome_crashpad_handler chromedriver chrome-wrapper \
         icudtl.dat libEGL.so libGLESv2.so libqt5_shim.so libqt6_shim.so libvk_swiftshader.so libvulkan.so.1 \
         locales product_logo_48.png resources.pak v8_context_snapshot.bin vk_swiftshader_icd.json; do
  if [ -e "$O/$f" ]; then cp -r "$O/$f" "$R/"; else echo "missing $f" >&2; missing=1; fi
done
# chromedriver and the Qt shims are optional; the browser itself is not.
for f in chrome resources.pak icudtl.dat v8_context_snapshot.bin locales; do
  [ -e "$R/$f" ] || { echo "the package has no $f" >&2; exit 1; }
done
# Two icon styles (3 Dec 2026): the menu/desktop entry gets Bold (altbrowse), the window keeps Classic (the
# product logos built in); Classic is also installed as altbrowse-classic (install-desktop-entry.sh --classic).
# Every hicolor size, so menus and panels get a sharp small icon. © Dot Diff Lock Labs (icon/README.md).
BOLD=$(cd "$(dirname "$0")/../branding/icon-bold" && pwd)
ICON=$(cd "$(dirname "$0")/../branding/icon" && pwd)
cp "$BOLD/AltBrowse-bold_256.png" "$R/altbrowse.png"
cp "$ICON/AltBrowse_256.png" "$R/altbrowse-classic.png"
for n in 16 22 24 32 48 64 128 256 512; do
  mkdir -p "$R/icons/hicolor/${n}x${n}/apps" && cp "$BOLD/AltBrowse-bold_$n.png" "$R/icons/hicolor/${n}x${n}/apps/altbrowse.png"
  cp "$ICON/AltBrowse_$n.png" "$R/icons/hicolor/${n}x${n}/apps/altbrowse-classic.png"
done
mkdir -p "$R/icons/hicolor/scalable/apps" && cp "$BOLD/AltBrowse-bold.svg" "$R/icons/hicolor/scalable/apps/altbrowse.svg"
cp "$ICON/AltBrowse.svg" "$R/icons/hicolor/scalable/apps/altbrowse-classic.svg"
cp "$ICON/README.md" "$R/icons/ICON-LICENCE.md"
cat > "$R/install-desktop-entry.sh" <<"EOS"
#!/bin/sh
# Adds AltBrowse to your desktop menu, run from wherever you unpacked it. The entry keeps its
# old file name (browsecraft.desktop, from before the rename), so it replaces a BrowseCraft one.
# The profile stays in ~/.config/browsecraft. --classic: the menu entry gets the Classic icon (default: Bold).
HERE="$(cd "$(dirname "$0")" && pwd)"
STYLE=altbrowse; [ "${1:-}" = --classic ] && STYLE=altbrowse-classic
mkdir -p "$HOME/.local/share/applications"
# The icon in the user's hicolor theme (every size), so the menu and the panel pick a sharp one.
if [ -d "$HERE/icons/hicolor" ]; then
  mkdir -p "$HOME/.local/share/icons" && cp -r "$HERE/icons/hicolor" "$HOME/.local/share/icons/"
  touch "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
  command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
  ICON=$STYLE
else
  ICON="$HERE/$STYLE.png"
fi
cat > "$HOME/.local/share/applications/browsecraft.desktop" <<EOD
[Desktop Entry]
Type=Application
Name=AltBrowse
GenericName=Web Browser
Comment=Your own browser, synced to your own server
Exec="$HERE/chrome" %U
Icon=$ICON
Terminal=false
Categories=Network;WebBrowser;
MimeType=text/html;x-scheme-handler/http;x-scheme-handler/https;
StartupWMClass=BrowseCraft
EOD
echo "Added AltBrowse to the menu (~/.local/share/applications/browsecraft.desktop)."
EOS
chmod +x "$R/install-desktop-entry.sh"
cd "$OUTDIR" && tar cf - "$N" | xz -T4 -6 > "$N.tar.xz" && rm -rf "$N"
sha256sum "$N.tar.xz" > "$N.tar.xz.sha256"
ls -la "$OUTDIR/$N.tar.xz"
