#!/bin/bash
# Installation sur un nouveau terminal uniquement.
set -euo pipefail
cd -- "$(dirname -- "$0")"
umask 022
fail(){ echo "$*" >&2; exit 1; }
(( EUID == 0 )) || fail 'Utiliser sudo bash install.sh'
base=/opt/loxya-kiosk
auto=/etc/xdg/labwc/autostart
conf=/etc/lightdm/pi-greeter.conf
save=/var/lib/loxya-kiosk/original
theme=/usr/share/themes/LoxyaKiosk/gtk-3.0
if [[ ${1:-} == undo ]]; then
    [[ -f $save/autostart ]] || fail 'Sauvegarde absente'
    for path in "$auto" "$conf"; do
        name=${path##*/}
        if [[ -f $save/$name.installed ]]; then
            cmp -s "$path" "$save/$name.installed" || cmp -s "$path" "$save/$name" || fail "Modification locale détectée : $path"
        fi
    done
    cp -a "$save/autostart" "$auto"
    if [[ -f $save/pi-greeter.conf ]]; then cp -a "$save/pi-greeter.conf" "$conf"; fi
    mv "$save" "$save.restored-$(date +%s)"
    echo "Configuration restaurée. Comptes, dépendances et profils conservés."
    exit 0
fi
url=${1:-}
[[ $url =~ ^https://[^[:space:]@]+$ ]] || fail 'Indiquer une URL HTTPS sans identifiants'
[[ -f $auto && ! -L $auto && ! -e $save ]] || fail 'Autostart absent ou installation existante'
! compgen -G "/etc/xdg/autostart/*loxya*.desktop" >/dev/null || fail 'Ancienne installation détectée. Consulter docs/terrain.md'
[[ ! -e $base/kiosk.sh || -f $base/.managed ]] || fail 'Script local existant'
for tool in chromium labwc kanshi; do command -v "$tool" >/dev/null || fail "Manque $tool"; done
if [[ -d local ]]; then
    command -v swaybg >/dev/null || fail 'Installer swaybg'
    for img in login transition avatar; do
        [[ $(od -An -tx1 -N8 "local/$img.png" | tr -d ' \n') == 89504e470d0a1a0a ]] || fail "PNG manquant ou incorrect : $img"
    done
    for key in wallpaper gtk-theme-name default-user-image; do
        [[ $(grep -c "^$key=" "$conf") == 1 ]] || fail "Clé absente ou ambiguë : $key"
    done
fi
groupadd -f loxya
install -d -m755 "$save" "$base"
cp -a "$auto" "$save/autostart"
touch "$base/.managed"
printf '%s\n' "$url" > "$base/url"
install -m755 files/kiosk.sh "$base/kiosk.sh"
if [[ -d local ]]; then
    cp -a "$conf" "$save/pi-greeter.conf"
    install -d -m755 "$theme"
    install -m644 files/gtk.css "$theme/gtk.css"
    install -m644 local/{login,transition,avatar}.png "$base/"
    sed -e "s|^wallpaper=.*|wallpaper=$base/login.png|" \
        -e "s|^default-user-image=.*|default-user-image=$base/avatar.png|" \
        -e 's/^gtk-theme-name=.*/gtk-theme-name=LoxyaKiosk/' "$conf" > "$save/pi-greeter.conf.installed"
    install -m644 "$save/pi-greeter.conf.installed" "$conf"
fi
install -m755 files/autostart "$save/autostart.installed"
install -m755 files/autostart "$auto"
echo 'Installation terminée. Vérifier les comptes et désactiver la connexion automatique avant le test.'
