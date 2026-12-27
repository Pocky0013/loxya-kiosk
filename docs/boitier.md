# Boutons et ruban lumineux V6.1 sur Raspberry Pi 4B

Le [kiosque standard](installation.md) fonctionne avec un clavier et une souris. **Sans boîtier, s’arrêter après `bash setup.sh`.** Aucun compte spécial, fil, pilote PWM ou service d’accessoires supplémentaire n’est nécessaire.

L’extension concerne le Pi 4B sous Raspberry Pi OS Trixie 64 bits avec LightDM et Labwc. La V6.1 a été [essayée sur SSD](terrain.md) après les essais sur microSD. Le kit public installe ses propres dépendances. Valider cette installation sur un support de test avant le passage au SSD. Conserver la microSD du prototype à part.

## Choisir son équipement

| Profil | Fonctionnement | Ressources réservées |
| --- | --- | --- |
| Sans accessoires | Chromium en mode kiosque, fermeture de session par Alt + F4 | Aucune broche réservée par le kit |
| Deux touches | Fin de session, réveil matériel et arrêt facultatif | GPIO17 et GPIO3, sans I²C1 |
| Ruban seul | Animation de démarrage et indication de l’état de la session | GPIO18, PWM0 et DMA 10 |
| Ensemble complet | Deux touches, animations et progression de l’arrêt | Les trois GPIO ci-dessus |

Le module ne configure ni le réseau ni le partage d’écran. Le suivi WayVNC est une option supplémentaire du profil avec touches. Laisser cette option désactivée sur un poste HDMI ordinaire.

## Avant de câbler

**Arrêter Linux et débrancher toutes les sources de courant, y compris le câble PoE, avant toute soudure ou modification.** La LED rouge peut rester allumée après l’arrêt. Les numéros BCM et les numéros des broches physiques diffèrent. Repérer la broche 1 à l’aide de la sérigraphie et du [brochage officiel](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#gpio). Les entrées du Pi ne tolèrent pas le 5 V.

Pour les boutons, contrôler d’abord le Pi sans la sortie du capteur raccordée à SCL.

```bash
pinctrl get 3
sudo raspi-config nonint get_i2c
vcgencmd bootloader_config
```

Le prototype indique `ip pu | hi` pour GPIO3 et `1` pour I²C désactivé. La configuration de réveil testée est `WAKE_ON_GPIO=1` et `POWER_OFF_ON_HALT=0`. Les valeurs implicites peuvent être absentes. Consulter [les options du bootloader](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#WAKE_ON_GPIO) avant tout changement.

Réserver GPIO3 exclusivement à cette entrée, y compris au démarrage. Ne pas activer I²C1, un autre pilote de bouton ou un overlay `gpio-shutdown` sur cette broche. Vérifier aussi les extensions connectées. Le contrôle logiciel ne détecte pas tous les conflits électriques. Si la broche est partagée ou si sa fonction est incertaine, laisser le capteur débranché.

## Raccordement du prototype

### Deux modules TTP223

| Signal | Cadenas | Marche / arrêt |
| --- | --- | --- |
| VCC | 3,3 V, broche 1 | 3,3 V, broche 17 |
| GND | Broche 9 | Broche 14 |
| I/O | GPIO17, broche 11 | GPIO3, broche 5, repérée SCL1 |
| Pastille A | Ouverte | Pont soudé |
| Pastille B | Ouverte | Ouverte |
| Sortie au repos, puis au toucher | 0 V puis 3,3 V | 3,3 V puis 0 V |

Sur la [variante rouge du TTP223](https://www.electronicoscaldas.com/datasheet/TTP223B-SMOD-RED.pdf), A inverse la polarité et B active la bascule. Vérifier la variante et les deux niveaux au multimètre avant raccordement. La LED du capteur ne suffit pas. La sortie CMOS du module Marche est directement reliée à une entrée dédiée sur le prototype. Sur le [Waveshare PoE HAT (E)](https://www.waveshare.com/wiki/PoE_HAT_%28E%29), le prototype utilise la reprise SCL. Vérifier hors tension sa continuité avec la broche 5. GPIO27 (broche 13) appartenait aux premiers essais et reste libre dans la V6.

### Cinq WS2812B 5 V, ordre GRB

| Entrée du ruban | Raccordement |
| --- | --- |
| +5 V | Broche 4 si le budget de courant du Pi le permet |
| GND | Broche 20, masse commune |
| DIN du premier pixel | GPIO18, broche 12, signal vers DIN avec 330 Ω en série près du ruban |

Respecter le sens des flèches. Le prototype utilise des fils courts et un signal direct de 3,3 V. Pour un ruban 5 V, préférer un adaptateur de niveau 74AHCT125 vers 5 V avant la résistance. Vérifier le découplage et prévoir un condensateur polarisé de 500 à 1 000 µF, 10 V, aux bornes de l’alimentation du ruban. Consulter les [recommandations NeoPixel](https://learn.adafruit.com/adafruit-neopixel-uberguide/best-practices/).

Dimensionner l’alimentation pour le Pi, le SSD, les accessoires USB et les LED, en comptant jusqu’à 300 mA pour cinq pixels à pleine puissance. Le HAT (E) est annoncé à 5 V / 2,5 A. Le fonctionnement de l’ensemble en charge reste à mesurer. Ne pas mettre les alimentations en parallèle.

Le [pilote rpi-ws281x](https://github.com/jgarff/rpi_ws281x#pwm) utilise le PWM de l’audio analogique. Vérifier `lsmod | grep snd_bcm2835`. Si le module est chargé et que la sortie jack peut être abandonnée, créer un fichier dédié **seulement s’il n’existe pas**, puis redémarrer le poste après sauvegarde.

```bash
sudo sh -C -c 'echo "blacklist snd_bcm2835" > /etc/modprobe.d/loxya-kiosk-v6.conf'
sudo reboot
```

Si le pilote reste chargé, ne pas forcer son retrait. Utiliser le profil sans ruban jusqu’à résolution du conflit. Pour restaurer la configuration précédente, supprimer uniquement ce fichier si créé ici, puis redémarrer. L’assistant ne modifie aucun réglage audio, I²C ou EEPROM.

## Installer après le kiosque

Depuis la racine du dépôt public, sous le compte de maintenance sur le Pi, lancer la commande suivante sans sudo.

```bash
bash setup.sh hardware
```

1. Choisir les deux boutons si les deux capteurs sont raccordés.
2. Avec les boutons, autoriser ou non l’arrêt réel. **Entrée conserve la simulation.** L’arrêt réel affecte toutes les sessions, même sur l’écran de connexion. Il est accessible à toute personne devant l’appareil.
3. Avec les boutons, choisir le suivi WayVNC si le serveur est déjà activé sur un réseau sûr. L’option ne modifie pas les règles d’accès du serveur.
4. Choisir le ruban indépendamment des boutons. Relire les options et confirmer. Deux réponses négatives aux choix matériels quittent sans installation.

L’assistant installe via APT les dépendances du profil. Les boutons utilisent gpiozero et lgpio. Le suivi VNC ajoute wlr-randr. Le ruban utilise les outils de compilation et un environnement Python isolé avec accès aux paquets système. Pip y installe `rpi-ws281x==5.0.0`. Prévoir Internet à l’installation. Le dépôt privé et les fichiers du prototype ne sont jamais requis.

Le service système `loxya-v6.service` démarre immédiatement puis à chaque démarrage, avec reprise sur erreur. Son code et son environnement résident dans `/opt/loxya-kiosk/v6/`. Il fonctionne sans SSH. Vérifier les choix et consulter les journaux avec les commandes suivantes.

```bash
systemctl is-enabled loxya-v6
systemctl status loxya-v6 --no-pager
systemctl cat loxya-v6 --no-pager
sudo journalctl -b -u loxya-v6 -n 60 --no-pager
```

## Adapter la lumière au diffuseur

Les animations reprennent les faibles intensités du prototype. Pour les ajuster sans modifier le code, créer un fichier texte `/etc/default/loxya-v6` avec `sudoedit /etc/default/loxya-v6`, accessible en écriture à root uniquement. Les valeurs par défaut sont les suivantes.

```ini
LOXYA_INTENSITE=100
LOXYA_PAUSE=30
```

L’intensité est un pourcentage du réglage du prototype, entre 10 et 200. À 100, le sommet bleu reste à 12 sur 255. La pause entre deux vagues de quatre secondes se règle de 0 à 3600 secondes. Utiliser des entiers puis lancer `sudo systemctl restart loxya-v6`. Une valeur hors plage empêche le démarrage. Le retrait conserve ce fichier.

## Essai sur le poste

- [ ] Relâcher les touches au moins une demi-seconde. Avec le ruban, observer trois vagues au lancement du service puis la respiration orange sur l’accueil.
- [ ] Ouvrir une session. Vérifier le vert de confirmation puis une vague bleue aller-retour de quatre secondes entre des pauses de trente secondes.
- [ ] Ouvrir une session A et relever son identifiant avec `loginctl list-sessions`. Toucher et relâcher le cadenas. Vérifier LightDM, la disparition de cette session et le maintien de la connexion SSH. Réessayer sur l’accueil (sans effet). Ouvrir le compte B puis refaire le test. Contrôler aussi le bureau administrateur qui doit rester ouvert.
- [ ] Maintenir Marche. La progression orange devient verte à 3 s. Relâcher avant 3 s pour annuler. À partir de 8 s, la barre devient rouge et le geste est annulé. Deux touches simultanées annulent la commande. Sans ruban, suivre le journal.
- [ ] En simulation, relâcher dans le vert et vérifier le journal sans arrêt. Avec `--poweroff`, sauvegarder toutes les sessions, puis relâcher entre 3 s incluses et 8 s exclues. Le service éteint les LED et demande un arrêt propre.
- [ ] Garder l’alimentation branchée. Une fois Linux complètement arrêté, toucher brièvement Marche. Le réveil repose sur GPIO3 et le firmware. Si le capteur n’est plus alimenté, le logiciel ne peut pas le réveiller. Vérifier le redémarrage du service sans SSH.

## Diagnostic et retrait

### Le ruban passe au vert puis au bleu sans arrêt

Maintenir Marche environ quatre secondes puis relâcher. Le vert indique que la durée est correcte, même en simulation. Contrôler les options et le journal :

```bash
systemctl show loxya-v6 -p ExecStart --no-pager
sudo journalctl -b -u loxya-v6 -n 30 --no-pager
```

Sans `--poweroff`, la simulation est volontaire. Avec cette option, le journal doit afficher « Arrêt confirmé au relâchement ». Les premières versions de test de la V6.1 ignoraient cette commande. Le correctif `012f8b6` est inclus dans la version publiée. Si le correctif a déjà été installé et testé sur le Pi, aucune réinstallation du service n’est nécessaire. Sinon, mettre à jour le dépôt et réinstaller le module comme indiqué plus bas.

### Voyants internes

Le voyant rouge PWR du Pi est distinct du ruban, de la LED verte ACT et du voyant du HAT PoE. L’installation standard les laisse inchangés. Le réglage PWR est disponible même sans boîtier.

Depuis le compte de maintenance, lancer `bash ~/loxya-kiosk/setup.sh customize`. Après WayVNC et la gestion des comptes, répondre **o** pour éteindre PWR. Répondre **n** à la question suivante si les accessoires sont déjà installés. Pour rétablir PWR, relancer le même assistant et accepter le rétablissement. Entrée conserve toujours l’état configuré.

- L’assistant écrit uniquement dans `/sys/class/leds/PWR/brightness`. L’effet immédiat a été observé sur le Pi 4B. Une règle udev dans `/etc/udev/rules.d/99-loxya-led.rules` répète l’extinction au démarrage de Linux. Vérifier après redémarrage avec `cat /sys/class/leds/PWR/brightness` (valeur attendue 0). Un bref éclairage au démarrage ou après arrêt reste possible. Un voyant éteint ne prouve pas que le Pi est hors tension.
- Si PWR est absent, le réglage est ignoré. L’assistant reconnaît l’ancienne règle manuelle identique et propose son retrait. Il préserve les liens symboliques et les règles différentes. Le rétablissement demande le rallumage immédiat, puis le système reprend la gestion normale au prochain démarrage.
- Le voyant rouge du Waveshare PoE HAT (E) reste indépendant. Pour limiter la fuite de lumière, masquer seulement le voyant avec un petit morceau d’adhésif isolant opaque, alimentation débranchée, sans couvrir les aérations.

Voir aussi [interface LED du noyau](https://docs.kernel.org/leds/leds-class.html) et [règles udev](https://manpages.debian.org/trixie/udev/udev.7.en.html).

### Déconnexion et accès distant

En V6.1, le cadenas appelle [loginctl terminate-session](https://manpages.debian.org/trixie/systemd/loginctl.1.en.html) sur la session Wayland active de seat0. Le service vérifie le groupe loxya, exclut le groupe sudo et contrôle la cible au relâchement. Les processus de la session sont arrêtés, y compris Chromium. Les saisies en cours peuvent être perdues. Aucun effacement de profil, aucune déconnexion côté serveur Loxya. Attendre le retour effectif à LightDM avant de quitter le terminal. En cas de doute, vérifier `loginctl list-sessions` depuis SSH.

Si VNC reste gris, vérifier `systemctl status wayvnc wayvnc-control` et `sudo wayvncctl --socket=/run/wayvnc/wayvncctl.sock output-list`. Le suivi demande un rattachement au changement de session. Le changement temporaire d’échelle ne concerne que la sortie virtuelle unique NOOP-1 à échelle 1. Une reconnexion peut être nécessaire. Voir [la maintenance VNC](maintenance.md#écran-distant).

### Retrait et réinstallation

Pour modifier le profil ou actualiser le module, relever les options avec `systemctl cat loxya-v6`, quitter le kiosque, retirer le service puis refaire la sélection depuis la version souhaitée du dépôt. Pour ne garder que le kiosque, exécuter seulement la première commande.

```bash
bash setup.sh hardware remove
bash setup.sh hardware
```

Le retrait conserve les paquets système, les réglages manuels et les sessions. Une unité modifiée localement bloque le retrait. Comparer le fichier sous `/etc/systemd/system/` avec `/opt/loxya-kiosk/v6/unit`. Un ancien prototype sous `/opt/loxya-v6` doit rester sur son support de test. Ne pas superposer les services.
