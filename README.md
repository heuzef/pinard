# pinard

Application web personnelle de gestion d'une cave à vin.

- **Stock privé** : le propriétaire gère ses bouteilles et leurs mouvements (entrées, sorties) depuis l'admin Django.
- **Galerie publique** : les bouteilles visibles et en stock, présentées en cartes avec photos, filtrables. L'accès peut être protégé par un mot de passe partagé.
- **Export PDF** : les visiteurs peuvent télécharger la liste à jour, datée.

Production : https://pinard.heuzef.com

## Stack

- Python 3.12+, Django 5.2 (LTS)
- SQLite (dans `db/`, contenu ignoré par git)
- Templates Django, CSS léger sans build ([Pico.css](https://picocss.com/))
- PDF : [WeasyPrint](https://weasyprint.org/)
- Gunicorn derrière un reverse proxy Caddy (HTTPS géré par Caddy)

## Déploiement

Serveur : Ubuntu 24.04 LTS (Python 3.12). Paquets système nécessaires :

```sh
sudo apt install -y \
  python3 \
  python3-venv \
  python3-pip \
  git \
  sqlite3 \
  libpango-1.0-0 \
  libpangoft2-1.0-0 \
  libharfbuzz-subset0 \
  fonts-dejavu-core
```

## Feuille de route

- [x] Projet Django initialisé
- [ ] Modèles `Bouteille` et `Mouvement` + admin
- [ ] Galerie publique + filtres (couleur, millésime, domaine, prix)
- [ ] Mot de passe galerie (`ReglagesGalerie`, 15 tentatives max)
- [ ] Export PDF
- [ ] Déploiement Gunicorn + sauvegarde de la base avant déploiement
- [ ] Tests

## Licence

Voir le fichier [LICENSE](LICENSE).
