#!/bin/bash
# Assistant de préparation d'un poste neuf. Git reste sous le compte de maintenance.
set -euo pipefail
cd -- "$(dirname -- "$0")"
fail(){ echo "$*" >&2; exit 1; }
(( EUID != 0 )) || fail 'Lancer bash setup.sh sans sudo.'
PATH="$PATH:/usr/sbin:/sbin"
mode=${1:-install}
case "$mode" in
    install|quick|customize|check|update|undo|add-user|hardware) ;;
    *) fail 'Usage : bash setup.sh [check|install|update|undo|add-user|hardware]' ;;
esac
ask(){
    local reply
    read -rp "$1 [o/N] " reply || exit 1
    [[ $reply == [oO] || $reply == oui ]]
}
state=/var/lib/loxya-kiosk/original
if [[ $mode == hardware && ${2:-} == remove && $# == 2 ]]; then
    ask 'Retirer uniquement le service des accessoires V6 ?' || exit 0
    exec sudo bash hardware/install.sh remove
fi
if [[ $mode == undo ]]; then
    ask 'Restaurer le bureau et le formulaire d’origine ?' || exit 0
    sudo bash install.sh undo
    sudo bash hardware/pwr.sh undo
    rm -f "$HOME/.local/share/applications/loxya-users.desktop"
    exit 0
fi

# Contrôles sans installation de paquet ni écriture système.
. /etc/os-release
echo "Système détecté : $PRETTY_NAME ($(dpkg --print-architecture))"
[[ ${VERSION_CODENAME:-} == trixie && $(dpkg --print-architecture) == arm64 ]] ||
    fail 'Version non validée. Utiliser Raspberry Pi OS Trixie 64 bits avec bureau.'
grep -aq 'Raspberry Pi' /proc/device-tree/model || fail 'Raspberry Pi non détecté.'
for tool in git sudo raspi-config lightdm labwc; do
    command -v "$tool" >/dev/null || fail "Outil manquant : $tool. Vérifier l’image avec bureau."
done
[[ $(systemctl get-default) == graphical.target && -f /etc/xdg/labwc/autostart &&
   -f /etc/lightdm/pi-greeter.conf && -f /etc/init.d/lightdm ]] || fail 'Bureau LightDM/Labwc requis.'
session=$(sudo lightdm --show-config 2>&1)
grep -Eq 'user-session=[[:space:]]*(rpd-)?labwc[[:space:]]*$' <<< "$session" || fail 'Session Labwc non reconnue.'
grep -Eq 'greeter-session=[[:space:]]*pi-greeter(-labwc)?[[:space:]]*$' <<< "$session" || fail 'Formulaire pi-greeter non reconnu.'
if compgen -G '/etc/xdg/autostart/*loxya*.desktop' >/dev/null || compgen -G "/opt/*/loxya/kiosk.sh" >/dev/null; then
    fail 'Prototype détecté. Utiliser un support neuf. Voir docs/terrain.md.'
fi
if id -nG | grep -qw loxya; then fail 'Utiliser un compte de maintenance hors du groupe loxya.'; fi
for file in install.sh personal.sh files/kiosk.sh files/autostart; do bash -n "$file"; done
[[ -r files/gtk.css ]] || fail 'Thème absent.'
echo 'Prérequis du bureau vérifiés.'
[[ $mode != check ]] || exit 0
if [[ $mode == install || $mode == quick ]]; then
    [[ ! -e $state ]] || fail 'Installation existante. Utiliser update ou undo.'
else
    [[ -f $state/autostart && -f /opt/loxya-kiosk/.managed ]] || fail 'Installation gérée absente.'
fi

if [[ $mode == add-user ]]; then
    [[ $# == 2 && $2 =~ ^[a-z][a-z0-9_-]{0,30}$ && $2 != root && $2 != loxya && $2 != "$(id -un)" ]] ||
        fail 'Usage : bash setup.sh add-user nouveau_login'
    if id "$2" >/dev/null 2>&1; then fail 'Ce compte existe déjà. Aucun changement.'; fi
    ask "Créer le compte Linux $2 pour le kiosque ?" || exit 0
    sudo adduser "$2"
    sudo usermod -aG loxya "$2"
    id -nG "$2" | grep -qw loxya || fail 'Groupe non appliqué.'
    echo "Compte $2 prêt pour la prochaine connexion Linux."
    exit 0
fi

if [[ $mode == hardware ]]; then
    shift
    (( $# == 0 )) || fail 'Usage : bash setup.sh hardware [remove]'
    grep -aq 'Raspberry Pi 4 Model B' /proc/device-tree/model || fail 'Accessoires V6 prévus pour le Pi 4B.'
    echo 'Voir docs/boitier.md. Garder les GPIO libres de tout autre usage.'
    options=()
    if ask 'Installer les deux touches (déconnexion immédiate du kiosque, marche/arrêt) GPIO17 et GPIO3 (I²C1 désactivé) ?'; then
        options+=(--buttons)
        if ask 'Autoriser l’arrêt réel au relâchement entre 3 et 8 secondes, même sur l’écran de connexion ?'; then
            options+=(--poweroff)
        fi
        if ask 'Suivre les changements de session sur un serveur WayVNC déjà activé ?'; then
            options+=(--vnc)
        fi
    fi
    if ask 'Installer les cinq LED sur GPIO18 (PWM disponible, son analogique désactivé) ?'; then
        options+=(--led)
    fi
    (( ${#options[@]} )) || { echo 'Aucun accessoire sélectionné.'; exit 0; }
    echo "Options du service V6.1 : ${options[*]}"
    ask 'Installer et démarrer le service des accessoires ?' || exit 0
    exec sudo bash hardware/install.sh "${options[@]}"
fi

umask 077
mkdir -p "$HOME/.local/state/loxya-kiosk"
log=$(mktemp "$HOME/.local/state/loxya-kiosk/$mode.XXXXXXXX.log")
echo "Journal des étapes : $log"
step(){ echo "$1"; printf '%s %s\n' "$(date -Is)" "$1" >> "$log"; }
trap 'rc=$?; if ((rc)); then step "Interruption (code $rc). Voir docs/maintenance.md"; fi' EXIT

private_images(){
    local remote key sshcmd
    read -rp 'Adresse SSH du dépôt (git@github.com:organisation/depot.git) : ' remote
    [[ $remote =~ ^git@github\.com:[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\.git$ ]] || fail 'Adresse SSH GitHub incorrecte.'
    key="$HOME/.ssh/loxya_kiosk"
    mkdir -p "$HOME/.ssh"
    if [[ ! -e $key && ! -e $key.pub ]]; then
        ssh-keygen -q -t ed25519 -C loxya-kiosk -f "$key"
    fi
    [[ -f $key && -f $key.pub ]] || fail 'Paire de clés incomplète. Aucun fichier remplacé.'
    echo 'Dans le dépôt privé, Settings → Deploy keys → Add deploy key. Laisser Allow write access décoché.'
    cat "$key.pub"
    echo 'Vérifier l’empreinte du serveur sur https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints'
    read -rp 'Une fois la clé publique ajoutée, appuyer sur Entrée. '
    sshcmd='ssh -o IdentitiesOnly=yes -i ~/.ssh/loxya_kiosk'
    GIT_SSH_COMMAND="$sshcmd" bash personal.sh "$remote"
    git -C personal config --local core.sshCommand "$sshcmd"
    for img in login transition avatar; do
        [[ -f personal/$img.png ]] || fail "Image absente : personal/$img.png"
    done
}

if [[ $mode == customize ]]; then
    if ask 'Configurer les images de connexion et de démarrage ?'; then
        if ask 'Utiliser un dépôt GitHub privé ?'; then
            private_images
        else
            echo 'Placer login.png, transition.png et avatar.png dans le dossier local/ du kit.'
        fi
        sudo bash install.sh images
    fi
    if ask 'Activer WayVNC sur ce réseau de confiance ?'; then
        sudo apt-get update
        sudo apt-get install -y wayvnc
        sudo raspi-config nonint do_vnc 0
    fi
    admin=$(id -un)
    if [[ -f /opt/loxya-kiosk/manage-local ]]; then
        if ask 'Utilisateurs Loxya — rétablir la demande du mot de passe administrateur ?'; then
            sudo bash install.sh --admin-standard
            step 'Mode standard rétabli. Fermer et rouvrir Utilisateurs Loxya.'
        fi
    else
        echo "Toute application ou personne contrôlant le bureau actif de $admin, y compris via VNC, pourra gérer et supprimer les comptes kiosque."
        if ask "Utilisateurs Loxya — autoriser $admin à gérer les comptes sans ressaisir son mot de passe sur ce bureau ?"; then
            if ! cmp -s files/users.py /opt/loxya-kiosk/users.py; then
                fail 'Gestionnaire différent. Vérifier les adaptations locales puis lancer bash setup.sh update avant de personnaliser.'
            fi
            sudo bash install.sh --admin-local "$admin"
            step 'Mode administrateur local activé. Fermer et rouvrir Utilisateurs Loxya.'
        fi
    fi
    sudo bash hardware/pwr.sh
    if ask 'Configurer le boîtier facultatif (voir docs/boitier.md) ?'; then
        exec bash setup.sh hardware
    fi
    exit 0
fi

if [[ $mode == update ]]; then
    option=${2:-}
    case "$option" in
        --admin-local)
            echo "Le bureau actif de $(id -un) pourra gérer les comptes kiosque sans redemander le mot de passe, y compris via VNC."
            ;;
        --admin-standard) echo 'Rétablir la demande de mot de passe administrateur.' ;;
        '') ;;
        *) fail 'Usage : bash setup.sh update [--admin-local|--admin-standard]' ;;
    esac
    ask 'Actualiser le gestionnaire de comptes, le lanceur et le démarrage Labwc depuis cette copie du projet ?' || exit 0
    step 'Mise à jour du kiosque'
    sudo bash install.sh update
    if [[ -n $option ]]; then sudo bash install.sh "$option" "$(id -un)"; fi
    step 'Mise à jour terminée. Fermer et rouvrir Utilisateurs Loxya.'
    exit 0
fi

read -rp 'URL HTTPS de Loxya sans identifiants : ' url
[[ $url =~ ^https://[[:alnum:].-]+(:[0-9]+)?(/[^[:space:]@?#]*)?$ ]] || fail 'Adresse HTTPS incorrecte.'
if [[ $mode == quick ]]; then
    read -rp 'Premier identifiant Linux du kiosque (différent du compte admin) : ' login
    users=("$login")
else
    read -rp 'Comptes Linux des collaborateurs séparés par des espaces : ' -a users
fi
(( ${#users[@]} )) || fail 'Indiquer au moins un compte.'
for user in "${users[@]}"; do
    [[ $user =~ ^[a-z][a-z0-9_-]{0,30}$ && $user != "$(id -un)" && $user != root && $user != loxya ]] || fail "Compte interdit : $user"
    if id "$user" >/dev/null 2>&1; then
        uid=$(id -u "$user")
        [[ $uid -ge 1000 && $uid -lt 60000 ]] || fail 'Compte système interdit.'
        if id -nG "$user" | grep -qw sudo; then fail 'Compte administrateur interdit.'; fi
        ask "Utiliser le compte existant $user en mode kiosque ?" || exit 1
    fi
done
vnc=no
packages=(chromium kanshi swaybg openssh-client python3-gi gir1.2-gtk-3.0 pkexec)
private=no
if [[ $mode != quick ]]; then
    if ask 'Activer WayVNC sur un réseau de confiance ?'; then
        packages+=(wayvnc)
        vnc=yes
    fi
    if ask 'Récupérer les trois PNG depuis un dépôt GitHub privé ?'; then
        private=yes
    else
        echo 'Les images déjà présentes dans personal/ ou local/ seront détectées automatiquement.'
    fi
fi
echo "Paquets : ${packages[*]}. Comptes : ${users[*]}. Connexion manuelle au démarrage."
ask 'Appliquer cette configuration sur ce poste ?' || exit 0
step 'Dépendances'
sudo apt-get update
sudo apt-get install -y "${packages[@]}"
if [[ $private == yes ]]; then
    step 'Synchronisation des images'
    private_images
fi
step 'Comptes et groupe'
sudo groupadd -f loxya
for user in "${users[@]}"; do
    if ! id "$user" >/dev/null 2>&1; then
        if [[ $mode == quick ]]; then
            sudo adduser --disabled-password --comment '' "$user"
            sudo passwd "$user"
        else
            sudo adduser "$user"
        fi
    fi
    sudo usermod -aG loxya "$user"
    id -nG "$user" | grep -qw loxya || fail 'Groupe non appliqué.'
done
step 'Démarrage graphique avec identification'
sudo raspi-config nonint do_boot_behaviour B3
session=$(sudo lightdm --show-config 2>&1)
tty=$(systemctl cat getty@tty1.service)
if grep -Eq 'autologin-user=[[:space:]]*[^[:space:]]' <<< "$session" ||
   grep -Eq '^ExecStart=.*--autologin' <<< "$tty"; then
    fail 'Connexion automatique encore active. Vérifier LightDM et tty1.'
fi
if [[ $vnc == yes ]]; then
    step 'Accès distant'
    sudo raspi-config nonint do_vnc 0
    systemctl is-enabled wayvnc.service
fi
step 'Installation du kiosque'
sudo bash install.sh "$url"
cmp files/autostart /etc/xdg/labwc/autostart
cmp files/kiosk.sh /opt/loxya-kiosk/kiosk.sh
step 'Installation terminée. Vérifier le réseau et fermer les autres sessions avant redémarrage.'
install -Dm644 files/loxya-users.desktop "$HOME/.local/share/applications/loxya-users.desktop"
echo 'Bureau administrateur → Utilisateurs Loxya. Options : bash ~/loxya-kiosk/setup.sh customize'
if ask 'Redémarrer maintenant ?'; then sudo reboot; fi
