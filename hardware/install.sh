#!/bin/bash
# Module indépendant du bureau. Ne remplace pas l'installation de test sur SD.
set -euo pipefail
cd -- "$(dirname -- "$0")"
umask 022
fail(){ echo "$*" >&2; exit 1; }
(( EUID == 0 )) || fail 'Utiliser bash setup.sh hardware depuis le compte de maintenance.'
base=/opt/loxya-kiosk
target=$base/v6
service=loxya-v6.service
unit=/etc/systemd/system/$service
marker='Loxya Kiosk GPIO v6'
[[ -f $base/.managed ]] || fail 'Installer le kiosque avant les accessoires.'
if [[ ${1:-} == remove ]]; then
    [[ $# == 1 && ! -L $target && -f $target/.managed && $(cat "$target/.managed") == "$marker" &&
       ! -L $unit && -f $unit ]] || fail 'Module non géré ou absent. Aucun retrait.'
    cmp -s "$unit" "$target/unit" || fail 'Service modifié localement. Vérifier la copie dans le module.'
    systemctl disable --now "$service"
    rm -- "$unit"
    systemctl daemon-reload
    rm -r -- "$target"
    echo 'Module retiré. Paquets système et verrous en cours conservés.'
    exit 0
fi
[[ ! -e $target && ! -L $target && ! -e $unit && ! -L $unit && ! -e /opt/loxya-v6 ]] ||
    fail 'V6 déjà présente. Vérifier docs/boitier.md avant de continuer.'
if systemctl cat "$service" >/dev/null 2>&1; then fail 'Un service homonyme existe déjà.'; fi
buttons=no
led=no
vnc=no
for arg in "$@"; do
    case "$arg" in
        --buttons) buttons=yes ;;
        --led) led=yes ;;
        --vnc) vnc=yes ;;
        --poweroff) ;;
        *) fail "Option inconnue $arg" ;;
    esac
done
# Valide les combinaisons et les conflits matériels avant de modifier le système.
python3 -I loxya_v6.py check "$@"
packages=()
if [[ $buttons == yes ]]; then
    packages+=(python3-gpiozero python3-lgpio python3-gi swaylock)
fi
if [[ $led == yes ]]; then
    packages+=(python3-venv python3-dev build-essential)
fi
if [[ $vnc == yes ]]; then
    systemctl is-enabled --quiet wayvnc.service || fail 'Activer WayVNC séparément avant le suivi.'
    packages+=(wlr-randr)
fi
apt-get update
apt-get install -y "${packages[@]}"
if [[ $buttons == yes ]]; then
    for tool in dm-tool systemd-run loginctl swaylock; do
        command -v "$tool" >/dev/null || fail "Outil absent $tool"
    done
    python3 -I -c 'import gpiozero, lgpio; from gi.repository import Gio, GLib'
fi
mkdir -m755 "$target"
created=no
rollback(){
    if [[ $created == yes ]]; then
        systemctl disable --now "$service" || true
        rm -f -- "$unit"
        systemctl daemon-reload || true
    fi
    rm -r -- "$target"
}
trap rollback EXIT
python=/usr/bin/python3
if [[ $led == yes ]]; then
    python3 -m venv --system-site-packages "$target/env"
    python=$target/env/bin/python
    "$python" -I -m pip install 'rpi-ws281x==5.0.0'
    "$python" -I -c 'from rpi_ws281x import PixelStrip, ws; print(ws.WS2811_STRIP_GRB)'
fi
install -m644 loxya_v6.py "$target/loxya_v6.py"
printf '%s\n' "$marker" > "$target/.managed"
cat > "$target/unit" <<UNIT
[Unit]
Description=Terminal Loxya V6 - accessoires
After=systemd-logind.service display-manager.service
Wants=systemd-logind.service
StartLimitIntervalSec=60
StartLimitBurst=5

[Service]
Type=simple
EnvironmentFile=-/etc/default/loxya-v6
ExecStart=$python -I -u $target/loxya_v6.py run $*
Restart=on-failure
RestartSec=4
TimeoutStopSec=25
UMask=0022

[Install]
WantedBy=multi-user.target
UNIT
install -m644 "$target/unit" "$unit"
created=yes
systemctl daemon-reload
systemctl enable --now "$service"
sleep 3
systemctl is-active --quiet "$service" || fail 'Démarrage en échec. Voir journalctl -u loxya-v6.'
trap - EXIT
echo "Module actif au démarrage avec les options $*"
