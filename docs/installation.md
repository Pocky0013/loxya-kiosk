# Installer un terminal sur une microSD ou un SSD vierge

Le projet fournit les scripts du kiosque. Raspberry Pi Imager fournit le système et APT télécharge les logiciels du kiosque depuis les dépôts de la distribution. Seule l’option ruban installe aussi un pilote via pip. Aucun fichier de la carte SD de test n’est nécessaire.

## 1. Préparer le support

Pour un essai sur microSD, sauvegarder les données puis choisir cette carte dans Imager et démarrer dessus. Ignorer le branchement USB du SSD. Choisir librement le login administrateur dans Imager. Le conserver hors du groupe `loxya`.

1. Sur le Mac ou le PC, ouvrir [Raspberry Pi Imager](https://www.raspberrypi.com/software/). Choisir le modèle de Raspberry et **Raspberry Pi OS avec bureau, Trixie 64 bits**. Vérifier la version proposée avant l’écriture. La variante Lite ne contient pas la session graphique requise.
2. Identifier le SSD par sa capacité. **L’écriture efface le support sélectionné.** Personnaliser le nom du poste, par exemple `loxya-kiosk`, le clavier, le pays, le fuseau horaire et le Wi-Fi si nécessaire. Créer un administrateur, par exemple `maintenance`, et activer SSH. Privilégier une clé publique du poste de maintenance.
3. Après vérification de l’écriture, éjecter le SSD. Pi éteint, retirer la carte SD et brancher le SSD sur un port USB 3. Démarrer avec une alimentation adaptée. Sur les premiers Pi 4, contrôler le [démarrage USB et le bootloader](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#usb-mass-storage-boot) en cas d’échec.
4. Depuis le Mac, lancer `ssh maintenance@loxya-kiosk.local` en adaptant les noms. Si nécessaire, utiliser l’adresse IP du Pi. Les commandes suivantes s’exécutent **sur le Pi**, depuis le compte de maintenance.

## Installation rapide ou avancée

Le [démarrage rapide](../README.md#démarrage-rapide) installe un seul compte depuis SSH. Dans une copie Git existante, utiliser `bash setup.sh quick`. La procédure avancée ci-dessous est une alternative à cette installation, utile pour créer plusieurs comptes en une fois.

Une fois installé, le compte de maintenance peut lancer `bash ~/loxya-kiosk/setup.sh customize`. Choisir séparément les images (dépôt privé ou fichiers dans `~/loxya-kiosk/local/`), WayVNC, la [gestion des comptes sans ressaisie du mot de passe administrateur](maintenance.md), le voyant rouge PWR et le matériel. Appuyer sur Entrée pour conserver le réglage actuel du voyant. Le réglage PWR est indépendant du service des boutons et du ruban. Lire les [prérequis GPIO et audio](boitier.md) avant le branchement. Les écrans personnalisés s’appliquent à la prochaine ouverture. Pour changer un profil matériel déjà installé, suivre la procédure de retrait du module.

## 2. Récupérer le kit public

```bash
sudo apt-get update &&
sudo apt-get install -y git &&
git clone https://github.com/Pocky0013/loxya-kiosk.git &&
cd loxya-kiosk &&
bash setup.sh check
```

Le contrôle vérifie la version, l’architecture, le matériel, LightDM, la session Labwc, le formulaire et la présence d’un ancien kiosque. Il peut demander le mot de passe sudo pour lire LightDM. Il ne change aucun réglage. Si une version plus récente de l’OS est refusée, garder le poste en l’état et consulter [le diagnostic](maintenance.md). Ne pas installer sur le prototype XDG.

Choisir maintenant [l’apparence](personnalisation.md). Pour des images locales, les copier avant la suite. Pour un dépôt privé, préparer les fichiers sur GitHub et garder la page des clés de déploiement ouverte. Pour le bureau standard, passer directement à la suite.

## 3. Configurer le kiosque

Depuis la racine du projet, lancer **sans sudo** :

```bash
bash setup.sh
```

1. Saisir l’URL HTTPS permanente, par exemple `https://materiel.example.org/`. Ne pas inclure d’identifiants, de jeton ni de lien temporaire. L’URL est lisible par tous les comptes du terminal.
2. Indiquer un ou plusieurs noms Linux séparés par des espaces, par exemple `alice bruno`. Garder l’administrateur hors du groupe `loxya`. Pour un compte existant, vérifier qu’il ne possède pas de démarrage personnel `~/.config/labwc/autostart` qui remplace celui du système.
3. Activer WayVNC uniquement pour un accès distant sur un réseau de confiance. Choisir ensuite si le kit doit télécharger un thème privé. Répondre `o` pour oui ou appuyer sur Entrée pour non.
4. Vérifier le résumé et confirmer. L’assistant installe Chromium, kanshi, swaybg, le client SSH et éventuellement WayVNC. Il ne lance aucune mise à niveau générale de l’OS.
5. Si demandé, suivre [la procédure GitHub](personnalisation.md#depot-prive). Pour chaque nouveau compte, saisir le mot de passe Linux dans `adduser` et valider les champs facultatifs. Les comptes Loxya restent indépendants.
6. Le kit configure le choix manuel des utilisateurs, vérifie la désactivation de la connexion automatique et installe le lanceur. Le redémarrage reste facultatif.

## 4. Valider le poste

Avant de redémarrer, garder un accès de secours par clavier ou SSH. En Wi-Fi, vérifier que la connexion est disponible sans session ouverte. Les permissions du profil doivent être vides et la reconnexion automatique active.

```bash
wifi=$(nmcli -g GENERAL.CONNECTION device show wlan0)
nmcli -f connection.permissions,connection.autoconnect connection show "$wifi"
systemctl is-enabled ssh
```

Si le redémarrage a été différé, utiliser `sudo reboot` après fermeture des sessions. Tester deux utilisateurs, la fermeture avec Alt + F4, le scanner et le retour au bureau du compte de maintenance. Voir la [recette sur site](terrain.md) et les [procédures de maintenance](maintenance.md).

## 5. Ajouter les accessoires V6.1 si le poste en est équipé

Le poste standard est prêt après l’étape 4. Les accessoires ne dépendent ni du thème ni de WayVNC. Sur un Pi 4B équipé, consulter [le câblage et les prérequis](boitier.md) avant de raccorder les composants, puis exécuter `bash setup.sh hardware`. On peut installer les boutons seuls, le ruban seul ou l’ensemble. Tester la fin de session et le réveil avant la mise en service. Si la vérification PWM interrompt l’installation, suivre le [guide du boîtier](boitier.md), redémarrer puis relancer uniquement `bash ~/loxya-kiosk/setup.sh hardware`. Les images, les comptes et le réseau restent en place.
