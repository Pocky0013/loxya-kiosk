# Loxya Kiosk

Un terminal partagé pour les équipes qui préparent et réceptionnent du matériel avec [Loxya](https://www.loxya.com/). Chaque personne ouvre sa session Linux et retrouve son propre profil Chromium sur le même poste. Aucun accès à la base de données de Loxya n’est nécessaire.

**Projet communautaire indépendant, en phase de test.** Le prototype tourne sur Raspberry Pi 4B avec Raspberry Pi OS Trixie 64 bits, LightDM et Labwc. Cette adaptation générique a été testée en simulation. La validation sur une installation vierge reste à faire.

## Utilisation au dépôt

1. Choisir son compte sur l’écran de connexion Linux.
2. Ouvrir sa session. Chromium démarre en plein écran, sans barre des tâches.
3. S’identifier dans Loxya si nécessaire. La durée de connexion dépend de l’instance.
4. Fermer la dernière fenêtre avec **Alt + F4** et vérifier le retour au choix des utilisateurs avant de quitter le poste.

Les comptes hors du groupe `loxya` gardent le bureau habituel. Le plein écran simplifie l’utilisation mais ne verrouille pas le système. Ce projet s’adresse à une équipe de confiance.

## Installer ou contribuer

- [Installation sur un Pi neuf et création des comptes](docs/installation.md)
- [Personnaliser les écrans avec des images locales ou un dépôt privé](docs/personnalisation.md)
- [Retour d’expérience, matériel et tests sur site](docs/terrain.md)
- [Maintenance, dépannage et retour arrière](docs/maintenance.md)

Pour tester le code sur Linux avec Bash, Git et les outils GNU, lancer `bash tests/check.sh` sans sudo. Le test utilise un répertoire temporaire et remplace les commandes graphiques par des simulations.

Pour signaler un problème, préciser le modèle du Pi, la version du système, le type d’affichage (HDMI ou VNC), les étapes et le résultat observé. Masquer les noms, adresses, identifiants et données de réservation avant d’ajouter une capture ou un journal.
