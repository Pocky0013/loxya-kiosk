#!/bin/bash
# Le téléchargement se termine avant cette exécution. Garder stdin pour le dialogue.
set -euo pipefail
[[ $EUID != 0 && -t 0 ]] || { echo 'Ouvrir un terminal interactif sans sudo.'; exit 1; }
ref=${1:-main}
if ! command -v git >/dev/null; then
    sudo apt-get update
    sudo apt-get install -y git
fi
dest=$HOME/loxya-kiosk
remote=https://github.com/Pocky0013/loxya-kiosk.git
if [[ ! -e $dest ]]; then
    git clone --depth 1 --branch "$ref" "$remote" "$dest"
else
    [[ ! -L $dest && -d $dest/.git && $(git -C "$dest" remote get-url origin) == "$remote" &&
       $(git -C "$dest" branch --show-current) == "$ref" &&
       -z $(git -C "$dest" status --porcelain) ]] ||
       { echo "Copie locale différente ou modifiée dans $dest. Rien remplacé."; exit 1; }
    git -C "$dest" pull --ff-only
fi
exec bash "$dest/setup.sh" quick
