# Deux écrans, deux rôles

| Image locale | Rôle | Préparation conseillée |
| --- | --- | --- |
| `personal/login.png` | Fond du choix des comptes | 1920 × 1080, logo centré vers 16 % de la hauteur, centre libre pour le formulaire |
| `personal/avatar.png` | Icône de compte par défaut | 256 × 256, PNG transparent avec marge |
| `personal/transition.png` | Fond derrière Chromium pendant son démarrage | 1920 × 1080, logo centré et texte court |

## Dépôt privé facultatif

Créer un dépôt privé distinct et déposer les trois PNG à sa racine. Sur le Pi, donner au compte de maintenance un accès en lecture seule, par exemple avec une clé de déploiement SSH. Depuis la racine du projet public, remplacer l’adresse d’exemple et lancer sans sudo avant [l’installation](installation.md).

```bash
bash personal.sh git@github.com:organisation/kiosk-prive.git
```

Le script clone le dépôt dans `personal/`. Les appels suivants récupèrent les mises à jour sans fusion automatique et refusent les changements locaux. Aucune connexion à Git n’est nécessaire au démarrage du kiosque.

## Choix des images

L’installateur utilise en priorité les trois images de `personal/`. Si aucune n’y figure, il cherche le dossier historique `local/`, qui permet aussi de copier les trois fichiers sans Git. Sans ces deux sources, le poste conserve son écran de connexion et démarre sans fond de transition. Un jeu incomplet, un lien symbolique ou une signature PNG incorrecte bloque la copie.

Git ignore ces deux dossiers dans le projet public. Ne jamais forcer leur ajout ni inclure de jeton dans l’adresse du dépôt. Seuls les trois PNG sont copiés depuis le dossier choisi. Ils sont lisibles par les utilisateurs du poste et le fond de connexion est visible avant identification.

## Affichage

Le thème [GTK](../files/gtk.css) utilise un fond bleu nuit, des champs sombres et un accent bleu. L’installateur modifie les clés `wallpaper`, `default-user-image` et `gtk-theme-name` de pi-greeter. Cette présentation apparaît avant toute identification, y compris pour l’administrateur. Les libellés et la disposition restent ceux du système.

Après connexion, swaybg affiche la transition en arrière-plan. Chromium la recouvre dès que sa fenêtre apparaît. Aucun délai ni contrôle du chargement de la page web n’est ajouté. Le fond peut donc disparaître avant que les données de Loxya soient chargées.

## Actualiser un thème installé

```bash
bash personal.sh
sudo bash install.sh images
```

Pour des fichiers copiés à la main, exécuter uniquement la seconde commande. Fermer et rouvrir la session pour vérifier les images. Si le terminal a été installé sans thème, suivre la procédure de [restauration et réinstallation](maintenance.md) pour activer le thème.
