# Exploiter le terminal

## Protéger le bureau de maintenance

- Pour une pause, fermer Utilisateurs Loxya puis exécuter `swaylock -c 08192c` dans un terminal **du bureau Wayland** de maintenance, sans sudo. Si nécessaire, installer `sudo apt install swaylock`. Taper le mot de passe Linux puis Entrée sur le fond uni pour revenir au bureau. Ne pas lancer une bascule LightDM en plus. Le verrouillage conserve les applications et ne révoque pas les droits des processus en cours.
- Pour laisser le poste au prochain collaborateur, enregistrer son travail puis fermer la session depuis le menu du bureau. Le bouton physique de déconnexion du kiosque ignore les comptes de maintenance. Quitter le client VNC seul ne ferme pas la session.
- Pour changer son propre mot de passe Linux, vérifier le compte avec `whoami` et lancer `passwd` sans sudo depuis ce bureau ou sa session SSH. Saisir le mot de passe actuel puis deux fois le nouveau. Les caractères restent invisibles. En SSH, garder la connexion ouverte le temps de vérifier le nouvel accès.

## Ajouter ou retirer un collaborateur

Depuis la session de maintenance, ouvrir **Utilisateurs Loxya**. Les changements sont soumis à l’autorisation système de PolicyKit. Au premier changement, saisir le mot de passe administrateur dans **Authenticate**. Les opérations suivantes dans cette fenêtre réutilisent le même processus autorisé. Il se termine à la fermeture ou après cinq minutes sans opération. Fermer l’utilitaire avant de quitter le poste ou de changer de session, y compris en VNC. Aucune règle générale de dispense de mot de passe n’est installée. Le formulaire de l’application concerne celui du collaborateur.

**Option pour un poste de confiance.** Lancer `bash ~/loxya-kiosk/setup.sh customize` avec le compte de maintenance. Après WayVNC, répondre **o** pour autoriser la gestion sans ressaisie. Si cette option est déjà installée, la question propose de rétablir la demande de mot de passe. **Entrée** conserve toujours le réglage actuel. Fermer et rouvrir l’utilitaire après tout changement. La commande directe depuis le dépôt reste `bash setup.sh update --admin-local`. Sudo peut demander le mot de passe pendant la configuration. La règle PolicyKit installée dans `/etc/polkit-1/rules.d/49-loxya-users.rules` autorise uniquement ce compte, membre de sudo et hors du groupe loxya, sur le bureau local actif de seat0, à lancer `/opt/loxya-kiosk/manage-local` sans nouvelle authentification. Chaque invocation traite une seule action. La confirmation de suppression reste obligatoire dans l’interface. Les mises à jour ordinaires conservent ce choix.

Toute application de cette session peut appeler cet outil, y compris une personne contrôlant le bureau par VNC. Fermer la session de maintenance avant de laisser le terminal accessible. Une session SSH seule ne bénéficie pas de cette dispense. Pour revenir au mode standard, fermer l’utilitaire et lancer `bash setup.sh update --admin-standard`. La restauration du bureau avec `undo` retire aussi la règle.

- **Ajouter** propose un identifiant Linux sans accents et en minuscules. Par exemple, `Mélanie` devient `melanie`. Vérifier l’aperçu avant de confirmer. Si ce login existe déjà, choisir un autre nom ou sélectionner le compte existant.
- **Actualiser** relit la liste des membres du groupe loxya et les sessions locales de seat0. Une session ouverte ne signifie pas que la personne est connectée au site web. Les comptes sudo et système sont exclus.
- **Changer le mot de passe** permet de définir un nouveau mot de passe, sans afficher l’ancien. L’application exige deux valeurs identiques, non vides et sur une seule ligne. Elle ne fixe aucune longueur minimale supplémentaire. Les règles Linux et PAM restent applicables. Choisir un mot de passe robuste, notamment si les connexions distantes sont permises.
- **Afficher les deux saisies** dévoile uniquement les champs en cours dans cette fenêtre. Les espaces, les majuscules et les accents sont conservés dans le mot de passe. Via VNC, toute personne qui voit l’écran local verra aussi ces champs. Chaque formulaire commence masqué.
- **Supprimer…** efface définitivement le compte Linux du kiosque, son dossier personnel (profil Chromium inclus) et sa boîte mail locale. Sauvegarder les fichiers utiles, fermer toutes ses sessions, puis cliquer sur **Actualiser**. Sélectionner le compte, retaper son identifiant exact et confirmer. Cette confirmation reste obligatoire pendant la période autorisée. Les fichiers hors du dossier personnel et de la boîte mail, les sauvegardes et les droits sur le site Loxya sont à traiter séparément. Aucun arrêt forcé des processus.
- **Suspendre** bloque les prochaines connexions Linux du compte par expiration, sans supprimer ses données ni fermer les sessions existantes. Demander à l’utilisateur de se déconnecter. **Réactiver** annule uniquement une suspension enregistrée par le kit dans `/var/lib/loxya-kiosk/suspended/`. Les échéances externes sont préservées. La colonne Accès indique la suspension dans le kit, indépendamment des restrictions externes. Le compte reste dans le groupe loxya.

Ces actions ne modifient pas les droits du site Loxya. Si Linux refuse le mot de passe après création, sélectionner le compte et réessayer avec **Changer le mot de passe**.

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

Cette commande remplace le lanceur Chromium, le démarrage Labwc et le gestionnaire de comptes. Fermer puis rouvrir Utilisateurs Loxya. Elle conserve l’URL, les comptes, les profils, le thème et la sauvegarde initiale. Le script vérifie les fichiers gérés, sauvegarde la version précédente dans `/var/lib/loxya-kiosk/update.*` et tente de la rétablir en cas d’erreur de copie. Sur une ancienne installation sans copie de référence du lanceur, vérifier manuellement les adaptations avant la première mise à jour. Relire les notes de version si les dépendances ou le thème changent. Pour les PNG seuls, suivre [la mise à jour du thème](personnalisation.md#actualiser-un-thème-installé).

## Interruption de l’assistant

Les journaux d’installation et de mise à jour se trouvent dans `~/.local/state/loxya-kiosk/` sous le compte de maintenance. Ils consignent les étapes et le code de sortie en cas d’échec. Lire aussi le message à l’écran. Pour diagnostiquer une incompatibilité, relever les informations suivantes.

```bash
cat /etc/os-release
dpkg --print-architecture
sudo lightdm --show-config
systemctl cat getty@tty1.service
```

Si le kiosque n’est pas encore installé, corriger l’erreur puis relancer `bash setup.sh`. Les comptes déjà créés pourront être repris. Si le kiosque est installé, utiliser `bash setup.sh undo` pour retrouver le bureau avant de réinstaller. Cela conserve les paquets, comptes, réglages de démarrage et accès distants. Pour désactiver WayVNC, voir la section Écran distant. Pour retirer l’accès aux images, supprimer la clé du poste dans les réglages du dépôt privé. Cette révocation ne supprime pas les copies locales.
