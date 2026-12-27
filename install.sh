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
rule=/etc/polkit-1/rules.d/49-loxya-users.rules
disable_local(){
    rm -f "$rule" "$base/manage-local"
}
if [[ ${1:-} == --admin-standard ]]; then
    disable_local
    exit 0
fi
if [[ ${1:-} == --admin-local ]]; then
    admin=${2:-}
    [[ $admin =~ ^[a-z][a-z0-9_-]{0,30}$ && $admin != root && $admin == "${SUDO_USER:-}" ]] || fail 'Compte de maintenance requis.'
    [[ -f $base/.managed && -f $save/autostart && -d ${rule%/*} ]] || fail 'Installation ou PolicyKit absent.'
    cmp files/users.py "$base/users.py"
    for item in /opt/ "$base" "$base/users.py"; do
        [[ ! -L $item && $(stat -c %u "$item") == 0 && -z $(find "$item" -maxdepth 0 -perm /022 -print) ]] || fail "Chemin non protégé : $item"
    done
    temp=$(mktemp "${rule%/*}/.loxya.XXXXXXXX")
    trap 'rm -f "$temp"' EXIT
    sed "s/@ADMIN@/$admin/g" files/49-loxya-users.rules > "$temp"
    chmod 644 "$temp"
    install -m755 files/manage-local "$base/manage-local"
    mv -f "$temp" "$rule"
    exit 0
fi
if [[ ${1:-} == update ]]; then
    [[ -f $base/.managed && -f $save/autostart ]] || fail 'Installation absente'
    cmp -s "$auto" "$save/autostart.installed" || fail 'Autostart modifié localement'
    if [[ -f $save/kiosk.sh.installed ]]; then
        cmp -s "$base/kiosk.sh" "$save/kiosk.sh.installed" || fail 'Lanceur modifié localement'
    fi
    bash -n files/kiosk.sh
    sh -n files/autostart
    backup=$(mktemp -d /var/lib/loxya-kiosk/update.XXXXXXXX)
    cp -a "$auto" "$base/kiosk.sh" "$backup/"
    if [[ -f $base/users.py ]]; then cp -a "$base/users.py" "$backup/users.py"; fi
    rollback_update(){
        if [[ -f $backup/users.py ]]; then
            cp -a "$backup/users.py" "$base/users.py"
        else
            rm -f "$base/users.py"
        fi
        cp -a "$backup/kiosk.sh" "$base/kiosk.sh"
        cp -a "$backup/autostart" "$auto"
        cp -a "$backup/autostart" "$save/autostart.installed"
        cp -a "$backup/kiosk.sh" "$save/kiosk.sh.installed"
    }
    trap rollback_update EXIT
    for src in kiosk.sh autostart; do
        install -m755 "files/$src" "$save/$src.installed"
    done
    install -m755 files/kiosk.sh "$base/kiosk.sh"
    install -m644 files/users.py "$base/users.py"
    install -m755 files/autostart "$auto"
    cmp files/users.py "$base/users.py"
    cmp files/kiosk.sh "$base/kiosk.sh"
    cmp files/autostart "$auto"
    trap - EXIT
    echo "Version précédente sauvegardée dans $backup"
    exit 0
fi
if [[ ${1:-} == undo ]]; then
    [[ ! -e $base/v6/.managed ]] || fail 'Retirer d’abord les accessoires avec bash setup.sh hardware remove.'
    [[ -f $save/autostart ]] || fail 'Sauvegarde absente'
    for path in "$auto" "$conf"; do
        name=${path##*/}
        if [[ -f $save/$name.installed ]]; then
            cmp -s "$path" "$save/$name.installed" || cmp -s "$path" "$save/$name" || fail "Modification locale détectée : $path"
        fi
    done
    disable_local
    cp -a "$save/autostart" "$auto"
    if [[ -f $save/pi-greeter.conf ]]; then cp -a "$save/pi-greeter.conf" "$conf"; fi
    mv "$save" "$save.restored-$(date +%s%N)"
    echo "Configuration restaurée. Comptes, dépendances et profils conservés."
    exit 0
fi
images=
for dir in personal local; do
    [[ ! -L $dir ]] || fail "Lien symbolique refusé : $dir"
    [[ -d $dir ]] || continue
    if [[ $dir == personal && ! -e personal/login.png && ! -e personal/transition.png && ! -e personal/avatar.png ]]; then
        continue
    fi
    images=$dir
    break
done
copy_images(){
    install -m644 "$images"/{login,transition,avatar}.png "$base/"
}
if [[ -n $images ]]; then
    command -v swaybg >/dev/null || fail 'Installer swaybg'
    for img in login transition avatar; do
        [[ -f $images/$img.png && ! -L $images/$img.png ]] || fail "PNG absent ou lien : $images/$img.png"
        [[ $(od -An -tx1 -N8 "$images/$img.png" | tr -d ' \n') == 89504e470d0a1a0a ]] || fail "PNG manquant ou incorrect : $img"
    done
fi
activate_theme(){
    cp -a "$conf" "$save/greeter.tmp"
    mv "$save/greeter.tmp" "$save/pi-greeter.conf"
    install -d -m755 "$theme"
    install -m644 files/gtk.css "$theme/gtk.css"
    copy_images
    sed -e "s|^wallpaper=.*|wallpaper=$base/login.png|" \
        -e "s|^default-user-image=.*|default-user-image=$base/avatar.png|" \
        -e 's/^gtk-theme-name=.*/gtk-theme-name=LoxyaKiosk/' "$conf" > "$save/pi-greeter.conf.installed"
    install -m644 "$save/pi-greeter.conf.installed" "$conf"
}
if [[ ${1:-} == images ]]; then
    [[ -n $images && -f $base/.managed && -f $save/autostart ]] || fail 'Images ou installation absentes'
    if [[ -f $save/pi-greeter.conf ]]; then
        copy_images
    else
        for key in wallpaper gtk-theme-name default-user-image; do
            [[ $(grep -c "^$key=" "$conf") == 1 ]] || fail "Clé absente ou ambiguë : $key"
        done
        activate_theme
    fi
    echo "Images mises à jour depuis $images/"
    exit 0
fi
url=${1:-}
[[ $url =~ ^https://[^[:space:]@]+$ ]] || fail 'Indiquer une URL HTTPS sans identifiants'
[[ -f $auto && ! -L $auto && ! -e $save ]] || fail 'Autostart absent ou installation existante'
! compgen -G "/etc/xdg/autostart/*loxya*.desktop" >/dev/null || fail 'Ancienne installation détectée. Consulter docs/terrain.md'
[[ ! -e $base/kiosk.sh || -f $base/.managed ]] || fail 'Script local existant'
for tool in chromium labwc kanshi; do command -v "$tool" >/dev/null || fail "Manque $tool"; done
if [[ -n $images ]]; then
    for key in wallpaper gtk-theme-name default-user-image; do
        [[ $(grep -c "^$key=" "$conf") == 1 ]] || fail "Clé absente ou ambiguë : $key"
    done
fi
groupadd -f loxya
install -d -m755 "$save" "$base"
cp -a "$auto" "$save/autostart"
restore_startup(){
    cp -a "$save/autostart" "$auto"
    if [[ -f $save/pi-greeter.conf ]]; then cp -a "$save/pi-greeter.conf" "$conf"; fi
    mv "$save" "$save.failed-$(date +%s%N)"
}
trap restore_startup EXIT
touch "$base/.managed"
install -m755 files/kiosk.sh "$save/kiosk.sh.installed"
printf '%s\n' "$url" > "$base/url"
install -m755 files/kiosk.sh "$base/kiosk.sh"
install -m644 files/users.py "$base/users.py"
if [[ -n $images ]]; then
    activate_theme
fi
install -m755 files/autostart "$save/autostart.installed"
install -m755 files/autostart "$auto"
trap - EXIT
echo 'Kiosque installé.'
