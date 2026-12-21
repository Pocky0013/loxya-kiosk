#!/bin/bash
# Session graphique d'un membre du groupe loxya.
set -u
id -nG | tr ' ' '\n' | grep -qx loxya || exit 0
base=/opt/loxya-kiosk
profile="$HOME/.config/loxya-kiosk/chromium"
finish() { labwc --exit; exit 0; }
fail() { logger -t loxya-kiosk "$1"; finish; }
umask 077
mkdir -p "$profile" || fail 'Profil indisponible'
url=$(cat "$base/url") || fail 'URL absente'
[[ $url =~ ^https://[^[:space:]@]+$ ]] || fail 'URL HTTPS incorrecte'
if [[ -f /var/lib/loxya-kiosk/original/pi-greeter.conf && -r $base/transition.png ]]; then
    swaybg -c '#051b3b' -i "$base/transition.png" -m fit &
fi
for attempt in 1 2 3; do
    chromium --kiosk --no-first-run --no-default-browser-check \
      --noerrdialogs --disable-session-crashed-bubble --disable-background-mode \
      --ozone-platform=wayland --user-data-dir="$profile" "$url"
    status=$?
    (( status == 0 )) && finish
    logger -t loxya-kiosk "Chromium code $status, essai $attempt/3"
    (( attempt == 3 )) || sleep 3
done
finish
