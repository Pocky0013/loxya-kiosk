#!/bin/bash
# Personnalisation indépendante des GPIO, du ruban et du service V6.1.
set -euo pipefail
(( EUID == 0 )) || exit 1
umask 022
rule=/etc/udev/rules.d/99-loxya-led.rules
led=/sys/class/leds/PWR/brightness
line='ACTION=="add", SUBSYSTEM=="leds", KERNEL=="PWR", ATTR{brightness}="0"'
legacy(){ printf '%s\n' "$line"; }
managed(){ echo '# loxya-kiosk PWR'; legacy; }
confirm(){
    local answer
    read -rp "$1 [o/N] " answer
    [[ $answer == o || $answer == O || $answer == oui ]]
}

if [[ -L $rule || ( -e $rule && ! -f $rule ) ]]; then
    echo "Voyant inchangé. Chemin réservé ou lien symbolique : $rule"
    exit 0
fi
if [[ -f $rule ]]; then
    if ! cmp -s "$rule" <(managed); then
        # La règle manuelle antérieure ne doit jamais être effacée par undo.
        if [[ ${1:-} == undo ]] || ! cmp -s "$rule" <(legacy); then
            echo "Règle locale conservée : $rule"
            exit 0
        fi
        echo 'Règle manuelle PWR reconnue.'
    fi
    if [[ ${1:-} != undo ]]; then
        confirm 'Rétablir le voyant rouge PWR du Raspberry Pi ?' || exit 0
    fi
    rm -- "$rule"
    if [[ -e $led ]]; then
        echo 1 > "$led" || echo 'Rallumage immédiat impossible. Redémarrer le Pi.'
    fi
    echo 'Règle PWR retirée. Le réglage système reprendra au prochain démarrage.'
elif [[ ${1:-} != undo ]]; then
    if [[ ! -f $led ]]; then
        echo 'Voyant PWR absent. Aucun changement.'
        exit 0
    fi
    confirm 'Éteindre le voyant rouge d’alimentation du Raspberry Pi pour limiter les fuites lumineuses ?' || exit 0
    # Créer la règle sans écraser un autre fichier. Ne pas déclencher les autres LED.
    (set -C; managed > "$rule")
    if ! echo 0 > "$led"; then
        rm -- "$rule"
        echo 'Extinction impossible. Règle retirée.' >&2
        exit 1
    fi
    echo 'Voyant rouge PWR éteint. Extinction prévue à chaque démarrage de Linux.'
fi
