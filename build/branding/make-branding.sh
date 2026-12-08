#!/bin/sh
# Makes AltBrowse's icons in Chromium's layout (out/<path in the Chromium tree>) from icon/ (Classic) and icon-bold/ (Bold,
# 3 Dec 2026: chromium.ico + tiles; see build/iconstyle.py) (Classic since 1 Dec 2026:
# the Alt suite icon, © Dot Diff Lock Labs, see icon/README.md): 16/22/24/32 px are the hand-drawn small sizes,
# 48 px and up the pack's own files, copied as they are; only the Windows tile sizes (176, 600) and the About
# page's 2x logo (44) are resized, from the 1024 art. Needs ImageMagick's convert (CONVERT="docker run ...
# convert" works). RESVG is no longer needed.
set -e
cd "$(dirname "$0")"
CONVERT=${CONVERT:-convert}
I=icon
T=chrome/app/theme
rm -rf out work && mkdir -p work
put() { mkdir -p "out/$(dirname "$2")"; cp "$1" "out/$2"; }
for d in "$T/chromium" "$T/chromium/linux"; do
  put $I/AltBrowse_24.png $d/product_logo_24.png
  for s in 48 64 128 256; do put $I/AltBrowse_$s.png $d/product_logo_$s.png; done
done
put $I/AltBrowse_16.png $T/chromium/product_logo_16.png
put $I/AltBrowse_16.png $T/default_100_percent/chromium/product_logo_16.png
put $I/AltBrowse_32.png $T/default_100_percent/chromium/product_logo_32.png
put $I/AltBrowse_16.png $T/default_100_percent/chromium/linux/product_logo_16.png
put $I/AltBrowse_32.png $T/default_100_percent/chromium/linux/product_logo_32.png
put $I/AltBrowse_32.png $T/default_200_percent/chromium/product_logo_16.png
put $I/AltBrowse_64.png $T/default_200_percent/chromium/product_logo_32.png
# Start menu tiles: the Bold icon (shortcut side, 3 Dec 2026).
$CONVERT icon-bold/AltBrowse-bold_1024.png -filter Lanczos -resize 600x600 PNG32:work/f600.png && put work/f600.png $T/chromium/win/tiles/Logo.png
$CONVERT icon-bold/AltBrowse-bold_1024.png -filter Lanczos -resize 176x176 PNG32:work/f176.png && put work/f176.png $T/chromium/win/tiles/SmallLogo.png
cp $I/AltBrowse.svg out/$T/chromium/product_logo.svg
cp $I/AltBrowse.svg out/$T/chromium/product_logo_animation.svg
$CONVERT $I/AltBrowse_22.png -colorspace Gray PNG32:work/mono22.png && put work/mono22.png $T/chromium/product_logo_22_mono.png
$CONVERT $I/AltBrowse_32.png out/$T/chromium/linux/product_logo_32.xpm
# Both styles inside chrome.exe / chrome.dll (3 Dec 2026, build/iconstyle.py): chromium.ico (IDR_MAINFRAME, the
# exe's first icon, what Explorer and the installer's shortcuts show) = Bold; altbrowse_classic.ico (exe index 7,
# chrome.dll IDR_ALTBROWSE_CLASSIC; the in-app default) = Classic. The other Windows icons stay Classic.
put icon-bold/AltBrowse-bold.ico $T/chromium/win/chromium.ico
put $I/AltBrowse.ico $T/chromium/win/altbrowse_classic.ico
for ico in app_list chromium_doc chromium_pdf; do put $I/AltBrowse.ico $T/chromium/win/$ico.ico; done
# The logo with the name beside it (About page), at 1x and 2x, dark and white text.
$CONVERT $I/AltBrowse_1024.png -filter Lanczos -resize 44x44 PNG32:work/f44.png
for scale in 1 2; do
  h=$((22 * scale)); dir=$T/default_$((scale * 100))_percent/chromium
  mkdir -p out/$dir
  for variant in dark white; do
    colour=$([ $variant = white ] && echo white || echo "#202124")
    name=$([ $variant = white ] && echo product_logo_name_22_white.png || echo product_logo_name_22.png)
    $CONVERT -background none -fill "$colour" -font /usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf -pointsize $((15 * scale)) label:AltBrowse PNG32:work/text.png
    cp $([ $scale = 1 ] && echo $I/AltBrowse_22.png || echo work/f44.png) work/logo.png
    $CONVERT work/text.png -background none -gravity west -splice $((4 * scale))x0 +repage PNG32:work/text2.png
    $CONVERT work/logo.png work/text2.png -background none -gravity center +append +repage PNG32:out/$dir/$name
  done
done
find out -type f | sort
