# Exploiter le terminal

## Ajouter ou retirer un collaborateur

Ouvrir la session graphique du compte ayant installé le kit. Dans le menu des applications, choisir **Utilisateurs Loxya**. Renseigner le nouvel identifiant et deux fois son mot de passe Linux (8 caractères minimum, sans deux-points), puis choisir **Créer le compte**. Autoriser l’action dans la fenêtre système de PolicyKit. Seuls les nouveaux comptes sont acceptés. En cas d’échec partiel, vérifier le compte et son appartenance au groupe avant de définir son mot de passe. Aucun mot de passe n’est enregistré par le kit. L’outil ne gère ni suppression ni attribution des droits dans l’application web.

Depuis la copie du projet, le compte de maintenance lance `bash setup.sh add-user operateur`. Choisir un nouveau login et définir son mot de passe Linux dans le dialogue adduser. Les comptes existants sont refusés par cet assistant. Aucun redémarrage ni changement des autres postes. Le compte dans l’application Loxya reste indépendant.

Créer manuellement un compte Linux individuel avec `sudo adduser operateur`, puis `sudo usermod -aG loxya operateur`. La nouvelle appartenance prend effet à la prochaine connexion. Contrôler avec `id operateur`.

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

## Voyant rouge PWR

Après une mise à jour du dépôt, lancer directement `bash setup.sh customize`. Le réglage est indépendant de la version du service. Le retrait des accessoires le conserve. La restauration complète avec `bash setup.sh undo` retire uniquement la règle PWR créée par le kit et restée intacte. [Diagnostic et rétablissement](boitier.md#voyants-internes).

## Accessoires V6.1

Le service facultatif se gère séparément. Contrôler le profil avec `systemctl cat loxya-v6` et les derniers événements avec `sudo journalctl -b -u loxya-v6 -n 60`. Après correction d’une erreur de configuration, lancer `sudo systemctl reset-failed loxya-v6` puis `sudo systemctl restart loxya-v6`. Son absence est normale sur un kiosque standard.

Consulter [le guide matériel](boitier.md) pour les options, les conflits de broches, l’audio analogique et le suivi VNC. Pour désactiver WayVNC, retirer aussi le suivi dans le profil V6.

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

Si le module V6.1 est installé, exécuter d’abord `bash setup.sh hardware remove` depuis le dépôt. Cette opération laisse les comptes et les profils intacts.

Depuis SSH, après fermeture des sessions concernées, lancer `sudo bash install.sh undo` dans le dépôt. La commande restaure le démarrage Labwc et, si personnalisé, le formulaire initial. Elle s’arrête en cas de modification concurrente. Comparer alors les fichiers avec les copies de `/var/lib/loxya-kiosk/original/` avant d’intervenir.

Les comptes, profils, fichiers installés, dépendances, réglages VNC et choix de connexion manuelle restent en place. Après une mise à jour du système, refaire les essais de connexion.

## Mettre à jour le logiciel

Fermer les sessions kiosque. Depuis le dépôt public, vérifier ses éventuelles modifications avec `git status` puis exécuter :

```bash
git pull --ff-only && bash setup.sh update
```

La mise à jour du kiosque ne remplace pas les accessoires. Pour actualiser la V6.1, suivre [le retrait et la réinstallation du module](boitier.md#diagnostic-et-retrait).

Cette commande remplace le lanceur Chromium et le démarrage Labwc. Elle conserve l’URL, les comptes, les profils, le thème et la sauvegarde initiale. Le script vérifie les fichiers gérés, sauvegarde la version précédente dans `/var/lib/loxya-kiosk/update.*` et tente de la rétablir en cas d’erreur de copie. Sur une ancienne installation sans copie de référence du lanceur, vérifier manuellement les adaptations avant la première mise à jour. Relire les notes de version si les dépendances ou le thème changent. Pour les PNG seuls, suivre [la mise à jour du thème](personnalisation.md#actualiser-un-thème-installé).

## Interruption de l’assistant

Les journaux d’installation et de mise à jour se trouvent dans `~/.local/state/loxya-kiosk/` sous le compte de maintenance. Ils consignent les étapes et le code de sortie en cas d’échec. Lire aussi le message à l’écran. Pour diagnostiquer une incompatibilité, relever les informations suivantes.

```bash
cat /etc/os-release
dpkg --print-architecture
sudo lightdm --show-config
systemctl cat getty@tty1.service
```

Si le kiosque n’est pas encore installé, corriger l’erreur puis relancer `bash setup.sh`. Les comptes déjà créés pourront être repris. Si le kiosque est installé, utiliser `bash setup.sh undo` pour retrouver le bureau avant de réinstaller. Cela conserve les paquets, comptes, réglages de démarrage et accès distants. Pour désactiver WayVNC, voir la section Écran distant. Pour retirer l’accès aux images, supprimer la clé du poste dans les réglages du dépôt privé. Cette révocation ne supprime pas les copies locales.
