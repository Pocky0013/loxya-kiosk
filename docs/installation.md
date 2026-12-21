# Installer un terminal neuf

Prévoir Raspberry Pi OS **avec bureau** (Trixie 64 bits), une connexion réseau et une alimentation adaptée. Créer un compte de maintenance dans Raspberry Pi Imager. Activer SSH si nécessaire et tester la connexion depuis un autre poste avant de modifier le démarrage.

## 1. Vérifier la session

Depuis le compte de maintenance, contrôler la configuration.

```bash
systemctl get-default
sudo lightdm --show-config
cat /etc/xdg/labwc/autostart
ls /usr/share/wayland-sessions/
```

Le prototype utilise `graphical.target`, `rpd-labwc` et `pi-greeter-labwc`. Le fichier de démarrage d’origine lance le bureau et le panneau. Si le poste utilise un autre environnement, arrêter ici. Vérifier aussi qu’aucun fichier personnel `~/.config/labwc/autostart` ne remplace celui du système dans les comptes concernés.

## 2. Installer les dépendances et récupérer le projet

```bash
sudo apt update
sudo apt install git chromium kanshi swaybg
git clone https://github.com/Pocky0013/loxya-kiosk.git
cd loxya-kiosk
bash tests/check.sh
```

Pour personnaliser les écrans, [préparer les trois images](personnalisation.md) maintenant. Sans images dans `personal/` ou `local/`, le formulaire actuel reste en place.

## 3. Configurer le kiosque

Remplacer le domaine d’exemple par l’adresse HTTPS de l’instance, sans mot de passe, jeton ni lien de connexion temporaire.

```bash
sudo bash install.sh 'https://materiel.example.org/'
sudo adduser operateur
sudo usermod -aG loxya operateur
id operateur
```

Remplacer `operateur` par un nom distinct pour chaque personne. Pour un compte existant, omettre `adduser`. Garder le compte de maintenance hors du groupe. Les comptes Linux et Loxya restent indépendants.

## 4. Démarrer sur le choix des utilisateurs

Sur le Wi-Fi, contrôler que la connexion peut s’établir sans session ouverte. Pour le profil actif sur wlan0, vérifier que les permissions sont vides et la connexion automatique activée.

```bash
wifi=$(nmcli -g GENERAL.CONNECTION device show wlan0)
nmcli -f connection.permissions,connection.autoconnect connection show "$wifi"
```

Sur le système testé, le mode B3 conserve le bureau et coupe les connexions automatiques graphique et console.

```bash
sudo raspi-config nonint do_boot_behaviour B3
sudo lightdm --show-config
systemctl cat getty@tty1.service | grep ExecStart
systemctl is-enabled ssh
```

Vérifier l’absence de compte dans `autologin-user` et de `--autologin` sur tty1. Si le poste est sans écran, configurer [VNC](maintenance.md) avant le redémarrage. Quand personne ne travaille sur le poste, lancer `sudo reboot`, puis faire la [recette](terrain.md).

Références utiles : [kiosque Raspberry Pi](https://www.raspberrypi.com/tutorials/how-to-use-a-raspberry-pi-in-kiosk-mode/) et [gestion des sessions Labwc](https://labwc.github.io/labwc.1.html).
