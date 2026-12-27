#!/bin/bash
# Exercices de l'assistant avec un système de fichiers temporaire et sudo simulé.
set -euo pipefail
cd "$(dirname "$0")/.."
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cp -r files personal.sh "$t/"
mkdir "$t/hardware"
cp hardware/loxya_v6.py "$t/hardware/"
for script in setup.sh install.sh hardware/install.sh hardware/pwr.sh; do
    sed -E "s#/(etc|opt|var/lib|usr/share|proc|sys)/#$t/root/\\1/#g;s/EUID == 0/EUID >= 0/" "$script" > "$t/$script"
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
    adduser) touch operator "created-${!#}" ;;
    bash) shift; exec /bin/bash "$@" ;;
    passwd|apt-get|raspi-config|groupadd|usermod|reboot) echo "$*" >> calls ;;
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
    second) test -e created-second ;;
    -nG\ second) echo loxya ;;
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
if bash setup.sh add-user admin <<< o; then exit 1; fi
if bash setup.sh add-user staff <<< o; then exit 1; fi
bash setup.sh add-user second <<< o
test -f created-second
grep -qx "usermod -aG loxya second" calls
grep -qx https://example.org root/opt/loxya-kiosk/url
# Le parcours standard ne doit jamais installer V6.
if grep -Eq 'gpiozero|lgpio|swaylock|python3-venv|wlr-randr' calls; then exit 1; fi
[[ ! -e root/opt/loxya-kiosk/v6 ]]
echo 'Raspberry Pi 4 Model B' > root/proc/device-tree/model
# Simulations locales, y compris APT, le service et le venv du ruban.
mkdir -p root/etc/systemd/system
cat > bin/systemctl <<'MOCK'
#!/bin/bash
echo "$*" >> system-actions
case "$1" in
    get-default) echo graphical.target ;;
    cat) exit 1 ;;
    is-active) [[ -z ${FAILED:-} ]] ;;
esac
MOCK
cat > bin/python3 <<'MOCK'
#!/bin/bash
echo "$*" >> "$HOME/python-actions"
if [[ $1 == -m && $2 == venv ]]; then
    mkdir -p "$4/bin"
    cp "$0" "$4/bin/python"
fi
exit 0
MOCK
echo 'echo "$*" >> "$HOME/apt-actions"' > bin/apt-get
chmod +x bin/{python3,systemctl,apt-get}
for tool in sleep dm-tool systemd-run loginctl swaylock; do ln -sf /bin/true "bin/$tool"; done
unit=root/etc/systemd/system/loxya-v6.service
module=root/opt/loxya-kiosk/v6
bash setup.sh hardware <<< $'n\nn'
bash setup.sh hardware <<< $'n\no\nn'
[[ ! -e $unit && ! -e home/apt-actions ]]
bash setup.sh hardware <<< $'o\nn\nn\nn\no'
grep -q 'run --buttons$' "$unit"
grep -q python3-gpiozero home/apt-actions
if grep -Eq 'python3-venv|build-essential' home/apt-actions; then exit 1; fi
if bash setup.sh undo <<< o; then exit 1; fi
if bash setup.sh hardware <<< $'n\no\no'; then exit 1; fi
echo '# local' >> "$unit"
if bash setup.sh hardware remove <<< o; then exit 1; fi
cp "$module/unit" "$unit"
bash setup.sh hardware remove <<< o
[[ ! -e $unit && ! -e $module ]]
: > home/apt-actions
bash setup.sh hardware <<< $'n\no\no'
grep -q 'run --led$' "$unit"
grep -q 'rpi-ws281x==5.0.0' home/python-actions
if grep -Eq 'gpiozero|lgpio|swaylock' home/apt-actions; then exit 1; fi
bash setup.sh hardware remove <<< o
if FAILED=1 bash setup.sh hardware <<< $'o\no\no\no\no'; then exit 1; fi
[[ ! -e $unit && ! -e $module ]]
bash setup.sh hardware <<< $'o\no\no\no\no'
grep -q 'run --buttons --poweroff --vnc --led$' "$unit"
grep -q 'enable --now loxya-v6.service' hardware/system-actions
bash setup.sh hardware remove <<< o
[[ -f root/opt/loxya-kiosk/kiosk.sh ]]
rm -f bin/{python3,apt-get}
echo 'echo graphical.target' > bin/systemctl
echo '# revision' >> files/kiosk.sh
cp root/opt/loxya-kiosk/kiosk.sh previous
cp root/opt/loxya-kiosk/users.py previous-users
echo '# nouveau gestionnaire' >> files/users.py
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
cmp previous-users root/opt/loxya-kiosk/users.py
cmp files/autostart root/etc/xdg/labwc/autostart
rm bin/install
bash setup.sh update <<< o
cmp files/users.py root/opt/loxya-kiosk/users.py
cmp files/kiosk.sh root/opt/loxya-kiosk/kiosk.sh
# Reproduire le propriétaire root dans l'arborescence temporaire du test.
mkdir -p root/etc/polkit-1/rules.d
sed -i 's/stat -c %u "\$item"/echo 0/' install.sh
rule=root/etc/polkit-1/rules.d/49-loxya-users.rules
helper=root/opt/loxya-kiosk/manage-local
if SUDO_USER=other bash install.sh --admin-local admin; then exit 1; fi
SUDO_USER=admin bash setup.sh update --admin-local <<< o
grep -q 'subject.user === "admin"' "$rule"
[[ -x $helper ]]
bash setup.sh update --admin-standard <<< o
[[ ! -e $helper && ! -e $rule ]]
SUDO_USER=admin bash install.sh --admin-local admin
echo '# local' >> root/opt/loxya-kiosk/kiosk.sh
if bash setup.sh update <<< o; then exit 1; fi
bash setup.sh undo <<< o
[[ ! -e $helper && ! -e $rule ]]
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
rm operator
mv personal keep-theme
: > calls
bash setup.sh quick <<< $'https://example.org\nstaff\no\nn'
test -f home/.local/share/applications/loxya-users.desktop
cmp files/users.py root/opt/loxya-kiosk/users.py
grep -qx 'passwd staff' calls
grep -q 'usermod -aG loxya staff' calls
if grep -Eq 'wayvnc|gpiozero|lgpio' calls; then exit 1; fi
mkdir local
cp source/*.png local/
bash setup.sh customize <<< $'o\nn\nn\nn\nn'
cmp local/login.png root/opt/loxya-kiosk/login.png
grep -q LoxyaKiosk root/etc/lightdm/pi-greeter.conf
# Personnalisation sans mise à jour, sur une installation rapide.
[[ ! -e $helper && ! -e $rule ]]
SUDO_USER=admin bash setup.sh customize <<< $'n\nn\no\nn'
[[ -x $helper ]]
grep -q 'subject.user === "admin"' "$rule"
bash setup.sh customize <<< $'n\nn\n\nn'
[[ -x $helper && -f $rule ]]
bash setup.sh customize <<< $'n\nn\no\nn'
[[ ! -e $helper && ! -e $rule ]]
# Le réglage de PWR ne requiert ni GPIO ni service. Les autres voyants sont intacts.
mkdir -p root/sys/class/leds/{PWR,ACT} root/etc/udev/rules.d
pwr=root/sys/class/leds/PWR/brightness
act=root/sys/class/leds/ACT/brightness
rule=root/etc/udev/rules.d/99-loxya-led.rules
echo 1 > "$pwr"
echo 42 > "$act"
bash setup.sh customize <<< $'n\nn\nn\n\nn'
[[ ! -e $rule && $(cat "$pwr") == 1 ]]
bash setup.sh customize <<< $'n\nn\nn\no\nn'
[[ $(cat "$pwr") == 0 && $(cat "$act") == 42 ]]
grep -Fx 'ACTION=="add", SUBSYSTEM=="leds", KERNEL=="PWR", ATTR{brightness}="0"' "$rule"
bash setup.sh customize <<< $'n\nn\nn\nn\nn'
[[ -f $rule && $(cat "$pwr") == 0 ]]
bash setup.sh customize <<< $'n\nn\nn\no\nn'
[[ ! -e $rule && $(cat "$pwr") == 1 ]]
echo 'custom' > "$rule"
bash setup.sh customize <<< $'n\nn\nn\nn'
grep -qx custom "$rule"
rm "$rule"
ln -s "$act" "$rule"
bash setup.sh customize <<< $'n\nn\nn\nn'
[[ -L $rule && $(cat "$act") == 42 ]]
rm "$rule"
bash setup.sh customize <<< $'n\nn\nn\no\nn'
sed -i '1d' "$rule"
bash hardware/pwr.sh undo
[[ -f $rule ]]
bash setup.sh customize <<< $'n\nn\nn\no\nn'
[[ ! -e $rule ]]
bash setup.sh customize <<< $'n\nn\nn\no\nn'
bash setup.sh undo <<< o
[[ ! -e $rule && $(cat "$pwr") == 1 && $(cat "$act") == 42 ]]
test ! -f home/.local/share/applications/loxya-users.desktop
sha256sum -c before
echo 'Installation rapide OK'
