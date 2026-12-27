# Du prototype au poste de préparation

Le prototype a été monté sur Raspberry Pi 4B Rev 1.1, 4 Go de RAM et microSD de 32 Go, avec Debian 13 Trixie 64 bits, LightDM, Labwc et Chromium. Les premiers essais ont été réalisés en Wi-Fi depuis un Mac via TigerVNC.

## Ce qui a été observé

Le lancement automatique de Chromium fonctionnait, mais le bureau apparaissait brièvement. Le prototype évite de lancer pcmanfm-pi et wf-panel-pi pour le groupe du kiosque et supprime une attente fixe de deux secondes. Un fond swaybg accompagne alors le lancement. Le formulaire GTK personnalisé, la transition et l’ouverture de Loxya ont été validés visuellement via VNC.

La version générique de ce dépôt appelle le lanceur depuis Labwc pour les collaborateurs et délègue au fichier d’origine pour les autres comptes. Elle utilise un nouveau chemin de profil. Elle ne doit pas être installée par-dessus le prototype historique qui utilisait le démarrage XDG. Conserver son installation et ses sauvegardes. Sur un nouveau support, repartir d’un système vierge et refaire les essais avant toute migration.

## Matériel prévu pour le poste physique

- Écran ASUS VA249HG, 23,8 pouces Full HD, HDMI et VESA 100 × 100. Bras mural adapté à la masse sans pied et à la paroi. Laisser du jeu aux câbles sur toute la course.
- Pi fixé séparément, câble micro-HDMI vers HDMI de 2 m, clavier, souris et lecteur QR USB.
- SSD SATA 2,5 pouces Kingston A400 240 Go et adaptateur StarTech USB 3 vers SATA. Démarrage sur SSD testé. Contrôler encore la stabilité avec tous les périphériques en charge.
- Boîtier imprimé en cours d’essai. Contrôler les dégagements du HAT, la ventilation et le budget électrique avec le SSD, le lecteur USB et le ruban.

## Essais du boîtier V6.1

Les premiers essais sur microSD ont validé les deux capteurs TTP223 et les cinq WS2812B. Le suivi VNC a été essayé sans moniteur sur la sortie virtuelle NOOP-1.

### Essai du 27 décembre 2026 sur SSD vierge

Sur Raspberry Pi 4B, Trixie arm64, LightDM et Labwc, avec les [accessoires](boitier.md) facultatifs :

- [x] Installation rapide depuis Git, création du compte et ouverture de la session du collaborateur.
- [x] Détection du conflit audio/PWM. Reprise de l’installation des accessoires après redémarrage. Fonctionnement du ruban.
- [x] Cadenas au relâchement, retour au choix des comptes LightDM et nouvelle connexion.
- [x] Progression orange puis verte, arrêt au relâchement et réveil avec la même touche après correction de la boucle dans `012f8b6`.

Le test de régression simule les boutons et le ruban jusqu’à l’appel de `systemctl`. Il vérifie aussi les appuis trop courts, les appuis prolongés au-delà du délai et le mode simulation. La CI ne coupe jamais l’alimentation du poste.

Le service est facultatif. Sur un poste sans boîtier, vérifier que les sessions s’ouvrent et se ferment au clavier sans unité loxya-v6. Sur un poste équipé, effectuer également [les essais des touches et des LED](boitier.md#essai-sur-le-poste).

## Recette sur une installation neuve

- [ ] Démarrage à froid sans utilisateur connecté, réseau opérationnel.
- [ ] Compte de maintenance avec bureau normal et ajout graphique d’un second collaborateur via **Utilisateurs Loxya**.
- [ ] Deux utilisateurs avec profils indépendants, sans apparition du bureau.
- [ ] Connexion Loxya, fermeture avec Alt + F4, retour au choix des comptes. Vérifier les cookies et la politique de session à la reconnexion.
- [ ] Essai du scanner sur du matériel de test, contrôle des caractères et de la touche finale avant une opération réelle.
- [ ] Veille et réveil de l’écran HDMI, reconnexion après une coupure réseau.
- [ ] Avant le passage au SSD, identifier les disques avec `lsblk -o NAME,MODEL,SIZE,TRAN,MOUNTPOINTS` et contrôler `sudo rpi-eeprom-update`. Préparer une sauvegarde, vérifier la cible et tester le démarrage sans microSD. Contrôler la racine avec `findmnt /`. Garder la carte de secours hors du Pi.
- [ ] Vérifier `vcgencmd get_throttled` en charge et la stabilité des périphériques USB.

Ne jamais publier une image du disque contenant des comptes ou des profils actifs.
