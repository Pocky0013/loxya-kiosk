# Deux écrans, deux rôles

| Image locale | Rôle | Préparation conseillée |
| --- | --- | --- |
| `local/login.png` | Fond du choix des comptes | 1920 × 1080, logo centré vers 16 % de la hauteur, centre libre pour le formulaire |
| `local/avatar.png` | Icône de compte par défaut | 256 × 256, PNG transparent avec marge |
| `local/transition.png` | Fond derrière Chromium pendant son démarrage | 1920 × 1080, logo centré et texte court |

Depuis la racine du dépôt, créer `mkdir -p local` et y copier les trois PNG avant installation. Ce répertoire est ignoré par Git. Ne pas y stocker de secrets. Les images installées sont lisibles par les utilisateurs du poste.

Le thème [GTK](../files/gtk.css) utilise un fond bleu nuit, des champs sombres et un accent bleu. L’installateur modifie les clés `wallpaper`, `default-user-image` et `gtk-theme-name` de pi-greeter. Cette présentation apparaît avant toute identification, y compris pour l’administrateur. Les libellés et la disposition restent ceux du système.

Après connexion, swaybg affiche la transition en arrière-plan. Chromium la recouvre dès que sa fenêtre apparaît. Aucun délai ni contrôle du chargement de la page web n’est ajouté. Le fond peut donc disparaître avant que les données de Loxya soient chargées.

Pour modifier une image après installation du thème, remplacer son exemplaire dans `/opt/loxya-kiosk/` avec `sudo install -m644 local/transition.png /opt/loxya-kiosk/transition.png` par exemple. Fermer et rouvrir la session pour vérifier le résultat.
