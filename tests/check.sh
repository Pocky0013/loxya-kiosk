#!/bin/bash
# Banc de test isolé, sans sudo, sans serveur graphique.
set -euo pipefail
cd "$(dirname "$0")/.."
bash tests/setup.sh
bash -n hardware/install.sh
python3 -B tests/hardware.py
python3 -B tests/users.py
bash -n install.sh
bash -n files/kiosk.sh
sh -n files/autostart
t=$(mktemp -d)
cp install.sh "$t/original"
trap 'rm -rf "$t"' EXIT
cp -r files personal.sh .gitignore "$t/"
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
git init -q
git check-ignore -q personal/login.png
git init -q source
cp local/*.png source/
echo private >> source/login.png
echo unrelated > source/other
publish(){
    git -C source add .
    git -C source -c user.name=Test -c user.email=test@example.org commit -qm test
}
publish
bash personal.sh "$t/source"
if bash install.sh images; then exit 1; fi
mv personal/avatar.png avatar.png
if bash install.sh "$url"; then exit 1; fi
ln -s ../avatar.png personal/avatar.png
if bash install.sh "$url"; then exit 1; fi
mv -f avatar.png personal/avatar.png
bash install.sh "$url"
dest=root/opt/loxya-kiosk
cmp source/login.png "$dest/login.png"
[[ ! -e $dest/other && ! -e $dest/.git ]]
echo changed >> source/transition.png
publish
bash personal.sh
bash install.sh images
cmp source/transition.png "$dest/transition.png"
echo dirty >> personal/login.png
if bash personal.sh; then exit 1; fi
echo broken > personal/avatar.png
if bash install.sh images; then exit 1; fi
cmp source/login.png "$dest/login.png"
bash install.sh undo
sha256sum -c before
mv personal private-copy
mkdir -p root/etc/xdg/autostart
touch root/etc/xdg/autostart/legacy-loxya.desktop
if bash install.sh "$url"; then exit 1; fi
echo 'Tests OK'
