#!/bin/bash
# Banc de test isolé, sans sudo, sans serveur graphique.
set -euo pipefail
cd "$(dirname "$0")/.."
bash -n install.sh
bash -n files/kiosk.sh
sh -n files/autostart
t=$(mktemp -d)
cp install.sh "$t/original"
trap 'rm -rf "$t"' EXIT
cp -r files "$t/"
cd "$t"
mkdir -p root/etc/{lightdm,xdg/labwc} bin home
export PATH="$t/bin:$PATH" HOME="$t/home" LOG="$t/log"
sed -e "s|/etc/|$t/root/etc/|g;s|/opt/|$t/root/opt/|g;s|/var/lib/|$t/root/var/lib/|g;s|/usr/share/|$t/root/usr/share/|g;s/EUID == 0/EUID >= 0/" original > install.sh
sed -i "s|/opt/|$t/root/opt/|g;s|/var/lib/|$t/root/var/lib/|g;s|/usr/bin/kanshi|kanshi|" files/kiosk.sh files/autostart
if grep -E "=[/]((opt|etc|var|usr)/)" install.sh; then exit 1; fi
for tool in groupadd logger sleep kanshi swaybg; do ln -s /bin/true "bin/$tool"; done
echo 'echo "${GROUP_TEST:-loxya}"' > bin/id
echo 'echo "$*" >> "$LOG"; exit "${STATUS:-0}"' > bin/chromium
echo 'echo "$*" >> "$LOG"' > bin/labwc
chmod +x bin/id bin/chromium bin/labwc
a=root/etc/xdg/labwc/autostart
g=root/etc/lightdm/pi-greeter.conf
echo 'echo desktop' > "$a"
printf '[greeter]\nwallpaper=default\ngtk-theme-name=default\ndefault-user-image=default\n' > "$g"
sha256sum "$a" "$g" > before
url=https://example.org
if bash install.sh http://example.org; then exit 1; fi
bash install.sh "$url"
if bash install.sh "$url"; then exit 1; fi
[[ $(GROUP_TEST=admin sh "$a") == desktop ]]
k=root/opt/loxya-kiosk/kiosk.sh
GROUP_TEST=admin bash "$k"
[[ ! -e log ]]
bash "$k"
grep -q -- "--kiosk.*$url" log
grep -qx -- --exit log
: > log
STATUS=7 bash "$k"
[[ $(grep -c -- --kiosk log) == 3 ]]
grep -qx -- --exit log
bash install.sh undo
sha256sum -c before
mkdir local
for img in avatar login transition; do printf '\211PNG\r\n\032\n' > "local/$img.png"; done
bash install.sh "$url"
grep -q 'gtk-theme-name=LoxyaKiosk' "$g"
bash install.sh undo
sha256sum -c before
mkdir -p root/etc/xdg/autostart
touch root/etc/xdg/autostart/legacy-loxya.desktop
if bash install.sh "$url"; then exit 1; fi
echo 'Tests OK'
