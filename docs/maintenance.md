# Exploiter le terminal

## Ajouter ou retirer un collaborateur

Créer un compte Linux individuel avec `sudo adduser operateur`, puis `sudo usermod -aG loxya operateur`. La nouvelle appartenance prend effet à la prochaine connexion. Contrôler avec `id operateur`.

La commande `sudo gpasswd -d operateur loxya` rend le bureau ordinaire à la prochaine session. Elle ne désactive pas le compte, ne supprime pas les cookies et ne révoque pas les accès Loxya. Traiter séparément ces points lors d’un départ.

## Écran distant

Sur un réseau de maintenance de confiance, si nécessaire, vérifier que Labwc est actif puis activer WayVNC.

```bash
pgrep -a labwc
sudo apt install wayvnc
sudo raspi-config nonint do_vnc 0
systemctl status wayvnc wayvnc-control --no-pager
grep LABWC_FALLBACK_OUTPUT /etc/xdg/labwc{,-greeter}/environment
```

Sur le Pi testé, les deux fichiers indiquaient `NOOP-1`. Avec TigerVNC Viewer, ouvrir le nom réseau du Pi ou son IP. Vérifier l’identité du serveur et utiliser le compte de la session active. La session visible est partagée avec le poste physique. Prévenir l’utilisateur avant une prise en main. Ne pas exposer VNC à Internet. Si le test est terminé, désactiver VNC depuis SSH avec `sudo raspi-config nonint do_vnc 1`.

[Documentation Raspberry Pi sur les accès distants](https://www.raspberrypi.com/documentation/computers/remote-access.html)

## Diagnostic

| Symptôme | Contrôle |
| --- | --- |
| Le bureau apparaît | Vérifier le groupe avec `id operateur`, la session Labwc et un éventuel autostart personnel. |
| Retour immédiat au choix du compte | Lire `journalctl -b -t loxya-kiosk --no-pager` et vérifier `chromium --version`. |
| La page reste hors ligne | Contrôler réseau, DNS, horloge et URL dans `/opt/loxya-kiosk/url`. Recharger avec Ctrl + R. |
| Le changement d’utilisateur semble bloqué | Fermer les fenêtres secondaires et vérifier que le processus principal Chromium quitte. |
| Écran VNC vide | Vérifier les deux services VNC, le greeter et la sortie de secours. |

Le lanceur effectue au maximum trois essais par session, séparés de trois secondes en cas de sortie non nulle. Un onglet figé ou une erreur réseau ne termine pas forcément Chromium. Chaque profil reste dans `~/.config/loxya-kiosk/chromium`. Une déconnexion Linux ne garantit pas la révocation de la session web.

## Restaurer le bureau

Depuis SSH, après fermeture des sessions concernées, lancer `sudo bash install.sh undo` dans le dépôt. La commande restaure le démarrage Labwc et, si personnalisé, le formulaire initial. Elle s’arrête en cas de modification concurrente. Comparer alors les fichiers avec les copies de `/var/lib/loxya-kiosk/original/` avant d’intervenir.

Les comptes, profils, fichiers installés, dépendances, réglages VNC et choix de connexion manuelle restent en place. Pour changer de version, restaurer avec l’ancien script avant de mettre à jour le dépôt et de réinstaller. Après une mise à jour du système, refaire les essais de connexion.
