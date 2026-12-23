# Du prototype au poste de préparation

Le prototype a été monté sur Raspberry Pi 4B Rev 1.1, 4 Go de RAM et microSD de 32 Go, avec Debian 13 Trixie 64 bits, LightDM, Labwc et Chromium. Les premiers essais ont été réalisés en Wi-Fi depuis un Mac via TigerVNC.

## Ce qui a été observé

Le lancement automatique de Chromium fonctionnait, mais le bureau apparaissait brièvement. Le prototype évite de lancer pcmanfm-pi et wf-panel-pi pour le groupe du kiosque et supprime une attente fixe de deux secondes. Un fond swaybg accompagne alors le lancement. Le formulaire GTK personnalisé, la transition et l’ouverture de Loxya ont été validés visuellement via VNC.

La version générique de ce dépôt appelle le lanceur depuis Labwc pour les collaborateurs et délègue au fichier d’origine pour les autres comptes. Elle utilise un nouveau chemin de profil. Elle ne doit pas être installée par-dessus le prototype historique qui utilisait le démarrage XDG. Conserver son installation et ses sauvegardes. Sur un nouveau support, repartir d’un système vierge et refaire les essais avant toute migration.

## Matériel prévu pour le poste physique

- Écran ASUS VA249HG, 23,8 pouces Full HD, HDMI et VESA 100 × 100. Bras mural adapté à la masse sans pied et à la paroi. Laisser du jeu aux câbles sur toute la course.
- Pi fixé séparément, câble micro-HDMI vers HDMI de 2 m, clavier, souris et lecteur QR USB.
- SSD SATA 2,5 pouces Kingston A400 240 Go et adaptateur StarTech USB 3 vers SATA. Démarrage et stabilité avec les périphériques branchés à confirmer.
- Boîtier imprimé en cours d’essai. Contrôler les dégagements du HAT, la ventilation et le budget électrique avec le SSD, le lecteur USB et le ruban.

## Essais du boîtier V6

Sur la microSD, les deux touches TTP223 et les cinq WS2812B fonctionnent avec les broches du [guide V6](boitier.md). Le prototype a effectué un cycle arrêt et réveil avec le même capteur sur GPIO3. La bascule VNC a été testée sans écran avec la sortie virtuelle NOOP-1. La première recette de la V6 est encourageante. Le déverrouillage unique, la séparation entre comptes et le rendu HDMI restent à contrôler en conditions réelles sur le kit public.

Le service est facultatif. Sur un poste sans boîtier, vérifier que les sessions s’ouvrent et se ferment au clavier sans unité loxya-v6. Sur un poste équipé, effectuer également [les essais des touches et des LED](boitier.md#essai-sur-le-poste).

## Recette sur une installation neuve

- [ ] Démarrage à froid sans utilisateur connecté, réseau opérationnel.
- [ ] Compte de maintenance avec bureau normal.
- [ ] Deux utilisateurs avec profils indépendants, sans apparition du bureau.
- [ ] Connexion Loxya, fermeture avec Alt + F4, retour au choix des comptes. Vérifier les cookies et la politique de session à la reconnexion.
- [ ] Essai du scanner sur du matériel de test, contrôle des caractères et de la touche finale avant une opération réelle.
- [ ] Veille et réveil de l’écran HDMI, reconnexion après une coupure réseau.
- [ ] Avant le passage au SSD, identifier les disques avec `lsblk -o NAME,MODEL,SIZE,TRAN,MOUNTPOINTS` et contrôler `sudo rpi-eeprom-update`. Préparer une sauvegarde, vérifier la cible et tester le démarrage sans microSD. Contrôler la racine avec `findmnt /`. Garder la carte de secours hors du Pi.
- [ ] Vérifier `vcgencmd get_throttled` en charge et la stabilité des périphériques USB.

Ne jamais publier une image du disque contenant des comptes ou des profils actifs.
