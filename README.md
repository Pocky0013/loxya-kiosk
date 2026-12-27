# Loxya Kiosk

Un terminal partagé pour les équipes qui préparent et réceptionnent du matériel avec [Loxya](https://www.loxya.com/). Chaque personne ouvre sa session Linux et retrouve son propre profil Chromium sur le même poste. Aucun accès à la base de données de Loxya n’est nécessaire.

**Projet communautaire indépendant, en phase de test.** Le prototype tourne sur Raspberry Pi 4B avec Raspberry Pi OS Trixie 64 bits, LightDM et Labwc. La V6.1 a été testée sur un SSD vierge. L’ouverture de session, la déconnexion par le cadenas, le ruban et le cycle arrêt/réveil avec le même bouton ont été confirmés sur le prototype. [Résultats et contrôles restants](docs/terrain.md).

## Démarrage rapide

Avec Raspberry Pi Imager, choisir **Raspberry Pi OS Trixie 64 bits avec bureau**, créer son compte de maintenance et configurer le réseau et SSH. Sur un support neuf, se connecter depuis son ordinateur en adaptant les deux noms.

```bash
ssh maintenance@loxya-kiosk.local
```

Sur le Pi, lancer cette ligne depuis le compte de maintenance.

```bash
curl -fsSL https://raw.githubusercontent.com/Pocky0013/loxya-kiosk/main/start.sh -o ~/loxya-start.sh && bash ~/loxya-start.sh
```

Utiliser une adresse complète commençant par `https://`, sans espaces ni identifiants. Le terminal ouvre une instance Loxya existante.

L’[installateur](start.sh) récupère le kit Git et lance l’assistant. Indiquer l’URL HTTPS de Loxya et le premier identifiant Linux (par exemple `operateur`, distinct de l’administrateur et du groupe `loxya`). Confirmer, définir le mot de passe puis accepter le redémarrage. Choisir le compte créé dans LightDM pour ouvrir Loxya. L’accès au site peut demander une identification séparée.

Depuis le bureau de maintenance, ouvrir [**Utilisateurs Loxya**](docs/maintenance.md) pour ajouter un collaborateur, voir les sessions locales, modifier un mot de passe, suspendre ou réactiver un accès et supprimer un compte local. **Personnaliser** plus tard les images, WayVNC, la gestion des comptes sans ressaisie, le [voyant rouge PWR](docs/boitier.md#voyants-internes) ou le boîtier avec `bash ~/loxya-kiosk/setup.sh customize`. Aucun accès GitHub privé requis pour le parcours standard. [Installation détaillée et options](docs/installation.md).

## Utiliser le terminal avec ou sans boîtier

**L’installation standard fonctionne sans boutons, sans ruban et sans service GPIO.** Un clavier suffit pour quitter le kiosque avec Alt + F4.

Sur un Pi 4B équipé, suivre le [guide du boîtier V6.1](docs/boitier.md) avant tout branchement. Après validation du kiosque, lancer `bash setup.sh hardware` pour choisir les deux touches capacitives, les cinq LED adressables ou les deux. L’arrêt réel et le suivi WayVNC sont des choix distincts, désactivés par défaut. Le service démarre automatiquement une fois installé.

## Pourquoi deux dépôts ?

Le dépôt public suffit pour installer le kiosque. Il contient les scripts communs et la documentation. Chaque organisation peut mettre à jour le kit sans publier ses fichiers internes. Le second dépôt est facultatif et appartient à l’organisation qui utilise le terminal.

| Besoin | Préparation |
| --- | --- |
| Garder l’apparence du système | Répondre non à la récupération d’un thème privé. |
| Habiller un seul poste sans GitHub privé | Copier les trois PNG dans `local/` avant l’installation. |
| Partager un thème entre plusieurs postes | Créer son propre dépôt privé. Chaque terminal le récupère dans `personal/` avec sa propre clé en lecture seule. |

[Préparer les images, configurer GitHub et actualiser le thème](docs/personnalisation.md). Les dossiers `local/` et `personal/` sont ignorés par le Git public. Les images déployées sont visibles sur le poste.

## Utilisation au dépôt

1. Choisir son compte sur l’écran de connexion Linux.
2. Ouvrir sa session. Chromium démarre en plein écran, sans barre des tâches.
3. S’identifier dans Loxya si nécessaire. La durée de connexion dépend de l’instance.
4. Fermer la dernière fenêtre avec **Alt + F4** et vérifier le retour au choix des utilisateurs avant de quitter le poste.

Les comptes hors du groupe `loxya` gardent le bureau habituel. Le plein écran simplifie l’utilisation mais ne verrouille pas le système. Ce projet s’adresse à une équipe de confiance.

Avec les boutons V6.1, le cadenas **ferme la session locale du kiosque** au relâchement. Terminer les saisies avant de le toucher. Attendre le retour à LightDM. La déconnexion Linux conserve le profil sur disque et ne révoque pas les cookies Loxya.

Depuis le compte de maintenance choisi dans Imager, lancer `bash setup.sh add-user operateur` pour ajouter un collaborateur Linux. Remplacer `operateur` par son identifiant. Les accès à Loxya se gèrent séparément.

## Installer ou contribuer

- [Installation sur un Pi neuf et création des comptes](docs/installation.md)
- [Personnaliser les écrans avec des images locales ou un dépôt privé](docs/personnalisation.md)
- [Boîtier V6.1, câblage, installation facultative, essais et retrait](docs/boitier.md)
- [Retour d’expérience, matériel et tests sur site](docs/terrain.md)
- [Maintenance, dépannage et retour arrière](docs/maintenance.md)

Pour tester le code sur Linux avec Bash, Git, Python 3 et les outils GNU, lancer `bash tests/check.sh` sans sudo. Le test utilise un répertoire temporaire et remplace les commandes graphiques, le gestionnaire de services et les périphériques par des simulations. Il ne nécessite aucun matériel ni paquet GPIO.

Pour signaler un problème, préciser le modèle du Pi, la version du système, le type d’affichage (HDMI ou VNC), les étapes et le résultat observé. Masquer les noms, adresses, identifiants et données de réservation avant d’ajouter une capture ou un journal.

GitHub Actions exécute ces tests et vérifie la syntaxe des scripts Bash à chaque ouverture, mise à jour ou réouverture de pull request, au passage en revue et sur chaque envoi vers `main`. Pour relancer les tests manuellement, ouvrir [Actions → CI](https://github.com/Pocky0013/loxya-kiosk/actions/workflows/ci.yml) et choisir **Run workflow**. Les essais sur le Pi restent nécessaires pour valider LightDM, le réveil et le ruban.
