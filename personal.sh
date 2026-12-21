#!/bin/bash
# Synchroniser les images avec les droits du compte de maintenance.
set -euo pipefail
cd -- "$(dirname -- "$0")"
umask 077
fail(){ echo "$*" >&2; exit 1; }
(( EUID != 0 )) || fail 'Lancer sans sudo'
(( $# <= 1 )) || fail 'Usage : bash personal.sh [adresse-du-dépôt]'
[[ ! -L personal ]] || fail 'Lien symbolique refusé'
if [[ ! -e personal ]]; then
    [[ -n ${1:-} ]] || fail 'Indiquer le dépôt à cloner'
    git clone -- "$1" personal
else
    [[ -d personal/.git ]] || fail 'Dossier personal existant sans dépôt indépendant'
    [[ $# == 0 || $(git -C personal remote get-url origin) == "$1" ]] || fail 'Dépôt différent'
    [[ -z $(git -C personal status --porcelain) ]] || fail 'Modifications locales dans personal'
    git -C personal pull --ff-only
fi
