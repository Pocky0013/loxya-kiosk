#!/bin/bash
# Exercices de l'assistant avec un système de fichiers temporaire et sudo simulé.
set -euo pipefail
cd "$(dirname "$0")/.."
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cp -r files personal.sh "$t/"
for script in setup.sh install.sh; do
    sed -E "s#/(etc|opt|var/lib|usr/share|proc)/#$t/root/\\1/#g;s/EUID == 0/EUID >= 0/" "$script" > "$t/$script"
done
cd "$t"
mkdir -p root/{proc/device-tree,etc/{lightdm,xdg/labwc,init.d}} bin home
export HOME="$t/home" PATH="$t/bin:$PATH"
export GIT_CONFIG_GLOBAL="$t/home/.gitconfig"
echo 'Raspberry Pi 4' > root/proc/device-tree/model
echo 'PRETTY_NAME=Test' > root/etc/os-release
echo 'VERSION_CODENAME=next' >> root/etc/os-release
touch root/etc/init.d/lightdm
echo desktop > root/etc/xdg/labwc/autostart
printf 'wallpaper=x\ngtk-theme-name=x\ndefault-user-image=x\n' > root/etc/lightdm/pi-greeter.conf
sha256sum root/etc/{xdg/labwc/autostart,lightdm/pi-greeter.conf} > before
cat > bin/sudo <<'MOCK'
#!/bin/bash
echo "$1" >> actions
case "$1" in
    lightdm) printf 'A user-session=rpd-labwc\nB greeter-session=pi-greeter-labwc\n' ;;
    adduser) touch operator ;;
    bash) shift; exec /bin/bash "$@" ;;
    apt-get|raspi-config|groupadd|usermod|reboot) echo "$*" >> calls ;;
    *) exit 1 ;;
esac
MOCK
cat > bin/id <<'MOCK'
#!/bin/bash
case "$*" in
    -un) echo admin ;;
    -nG) echo sudo ;;
    -nG\ staff) echo loxya ;;
    staff) test -e operator ;;
    *) exit 1 ;;
esac
MOCK
echo 'echo arm64' > bin/dpkg
echo 'echo graphical.target' > bin/systemctl
chmod +x bin/*
for tool in groupadd raspi-config lightdm labwc chromium kanshi swaybg; do ln -s /bin/true "bin/$tool"; done
[[ $(command -v sudo) == "$t/bin/sudo" ]]
if bash setup.sh check; then exit 1; fi
[[ ! -f actions ]]
sed -i s/next/trixie/ root/etc/os-release
bash setup.sh check
mkdir -p root/etc/xdg/autostart
touch root/etc/xdg/autostart/loxya.desktop
if bash setup.sh check; then exit 1; fi
rm root/etc/xdg/autostart/loxya.desktop
if bash setup.sh <<< $'https://example.org\nadmin'; then exit 1; fi
[[ ! -f calls ]]
bash setup.sh <<< $'https://example.org\nstaff\no\nn\no\nn'
grep -q 'nonint do_vnc 0' calls
grep -q 'nonint do_boot_behaviour B3' calls
! grep -q reboot calls || exit 1
test -f operator
grep -qx https://example.org root/opt/loxya-kiosk/url
echo '# revision' >> files/kiosk.sh
cp root/opt/loxya-kiosk/kiosk.sh previous
cat > bin/install <<'MOCK'
#!/bin/bash
if [[ ${!#} == */etc/xdg/labwc/autostart ]]; then
    echo 'Échec simulé de la dernière copie' >&2
    exit 42
fi
exec /usr/bin/install "$@"
MOCK
chmod +x bin/install
if bash setup.sh update <<< o; then exit 1; else [[ $? == 42 ]]; fi
cmp previous root/opt/loxya-kiosk/kiosk.sh
cmp files/autostart root/etc/xdg/labwc/autostart
rm bin/install
bash setup.sh update <<< o
cmp files/kiosk.sh root/opt/loxya-kiosk/kiosk.sh
echo '# local' >> root/opt/loxya-kiosk/kiosk.sh
if bash setup.sh update <<< o; then exit 1; fi
bash setup.sh undo <<< o
sha256sum -c before
rm operator
# Dépôt SSH simulé par une redirection Git vers un dépôt local.
git init -q source
for img in login transition avatar; do printf '\211PNG\r\n\032\n' > "source/$img.png"; done
git -C source add .
git -C source -c user.name=test -c user.email=test@example.org commit -qm images
git config --file "$GIT_CONFIG_GLOBAL" url."$t/source".insteadOf git@github.com:test/images.git
mkdir -m700 home/.ssh
touch home/.ssh/loxya_kiosk
echo example > home/.ssh/loxya_kiosk.pub
bash setup.sh <<< $'https://example.org\nstaff\nn\no\no\ngit@github.com:test/images.git\n\nn'
cmp source/login.png root/opt/loxya-kiosk/login.png
git -C personal config core.sshCommand | grep -q IdentitiesOnly
if grep -rE 'example.org|github.com|staff' home/.local/state; then exit 1; fi
bash setup.sh undo <<< o
sha256sum -c before
echo 'Assistant OK'
