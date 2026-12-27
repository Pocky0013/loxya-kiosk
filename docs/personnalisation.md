# Deux écrans, deux rôles

| Image locale | Rôle | Préparation conseillée |
| --- | --- | --- |
| `personal/login.png` | Fond du choix des comptes | 1920 × 1080, logo centré vers 16 % de la hauteur, centre libre pour le formulaire |
| `personal/avatar.png` | Icône de compte par défaut | 256 × 256, PNG transparent avec marge |
| `personal/transition.png` | Fond derrière Chromium pendant son démarrage | 1920 × 1080, logo centré et texte court |

Après une installation rapide, lancer `bash ~/loxya-kiosk/setup.sh customize` depuis le compte de maintenance. Pour un thème local, déposer préalablement les trois images dans `~/loxya-kiosk/local/`. Une copie privée dans `personal/` reste prioritaire.

## Voyant rouge d’alimentation

Pour modifier uniquement ce voyant, répondre **n** pour les images, **n** pour WayVNC, **o** pour éteindre ou rétablir PWR, puis **n** pour le boîtier. Vérifier le libellé avant de confirmer. L’option est omise si le voyant est indisponible. Le voyant vert et les LED du boîtier conservent leur réglage. Voir [Voyants internes](boitier.md#voyants-internes).

## Trois façons de préparer le terminal

**Apparence du système.** Sur une copie neuve du projet, lancer `bash setup.sh` et répondre non à la question sur le dépôt privé. Aucun compte GitHub n’est nécessaire.

**Images locales.** Créer le dossier avec `mkdir -p local` dans le projet puis y copier `login.png`, `transition.png` et `avatar.png`. Lancer l’assistant et répondre non à la récupération privée. Cette option convient aussi aux organisations qui ne souhaitent pas héberger leurs images sur GitHub.

<a id="depot-prive"></a>
## Dépôt privé de votre organisation

Cette option permet de distribuer une même identité visuelle à plusieurs postes sans modifier le kit commun. Un seul dépôt privé suffit pour tous les postes qui partagent les mêmes images. Les mises à jour se font à la demande.

### Préparation sur GitHub

1. Dans votre compte ou organisation, [créer un dépôt](https://github.com/new) indépendant, par exemple `kiosk-visuels`. Sélectionner **Private**. Aucune copie du code public n’est nécessaire.
2. Sur la branche par défaut, ajouter ensemble les trois PNG du tableau **à la racine du dépôt**. Respecter les minuscules. Ne pas créer de sous-dossier `personal`. Un README facultatif peut décrire le thème.
3. Dans **Code → SSH**, copier l’adresse de la forme `git@github.com:organisation/kiosk-visuels.git`. Ouvrir **Settings → Deploy keys → Add deploy key**. Un administrateur du dépôt doit pouvoir ajouter la clé. Si l’organisation interdit ces clés, choisir les images locales.

### Association d’un poste

1. Sur le Pi, lancer `bash setup.sh` depuis le projet public. Répondre oui à la récupération du thème et confirmer l’installation. Après l’installation des dépendances, coller l’adresse SSH demandée.
2. L’assistant génère une paire Ed25519 dans `~/.ssh/loxya_kiosk` et `~/.ssh/loxya_kiosk.pub` ou réutilise la paire existante. Choisir une phrase secrète si souhaité. Elle pourra être demandée lors des synchronisations. La clé utilisée pour administrer le Pi depuis votre ordinateur est indépendante.
3. Copier uniquement la ligne publique affichée, qui commence par `ssh-ed25519`. Dans GitHub, nommer la clé d’après le poste, coller cette ligne, laisser **Allow write access** décoché et valider. Ne jamais copier la clé privée hors du Pi. [Guide GitHub des clés de déploiement](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/managing-deploy-keys).
4. Revenir au terminal et appuyer sur Entrée. Au premier accès, comparer l’empreinte proposée avec les [empreintes officielles de GitHub](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints) avant de l’accepter. En cas de différence, interrompre la connexion.
5. Le kit clone le dépôt dans `personal/` et mémorise le choix de clé dans la configuration Git de cette copie uniquement. L’installation continue après vérification des fichiers. Le démarrage quotidien du kiosque ne contacte pas GitHub.

Pour un autre terminal, reprendre l’association avec une nouvelle clé propre à ce poste. Pour révoquer un terminal, retirer sa clé dans **Deploy keys**. Le dépôt reste accessible aux autres postes.

## Choix des images

L’installateur utilise en priorité les trois images de `personal/`. Si aucune n’y figure, il cherche le dossier historique `local/`, qui permet aussi de copier les trois fichiers sans Git. Sans ces deux sources, le poste conserve son écran de connexion et démarre sans fond de transition. Un jeu incomplet, un lien symbolique ou une signature PNG incorrecte bloque la copie.

Git ignore ces deux dossiers dans le projet public. Ne jamais forcer leur ajout ni inclure de jeton dans l’adresse du dépôt. Seuls les trois PNG sont copiés depuis le dossier choisi. Ils sont lisibles par les utilisateurs du poste et le fond de connexion est visible avant identification.

## Affichage

Le thème [GTK](../files/gtk.css) utilise un fond bleu nuit, des champs sombres et un accent bleu. L’installateur modifie les clés `wallpaper`, `default-user-image` et `gtk-theme-name` de pi-greeter. Cette présentation apparaît avant toute identification, y compris pour l’administrateur. Les libellés et la disposition restent ceux du système.

Après connexion, swaybg affiche la transition en arrière-plan. Chromium la recouvre dès que sa fenêtre apparaît. Aucun délai ni contrôle du chargement de la page web n’est ajouté. Le fond peut donc disparaître avant que les données de Loxya soient chargées.

## Actualiser un thème installé

```bash
bash personal.sh &&
sudo bash install.sh images
```

Pour des fichiers copiés à la main, exécuter uniquement la seconde commande. Fermer et rouvrir la session pour vérifier les images. Si le terminal a été installé sans thème, suivre la procédure de [restauration et réinstallation](maintenance.md) pour activer le thème.
