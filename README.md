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

### Mise en production du serveur

```sh
su heuzef
export XDG_RUNTIME_DIR=/run/user/$(id -u) # Requis, si la connexion est effectuée via `su heuzef`
cd ~/GIT/pinard && git pull

# Environnement Python du projet
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# Configuration de production : nouvelle clé secrète, DJANGO_DEBUG=False,
# DJANGO_ALLOWED_HOSTS=pinard.heuzef.com, DJANGO_CSRF_TRUSTED_ORIGINS=https://pinard.heuzef.com
cp .env.example .env && nano .env

# Service Gunicorn : lien vers le fichier du dépôt, puis activation
mkdir -p ~/.config/systemd/user
ln -s ~/GIT/pinard/deploy/pinard.service ~/.config/systemd/user/pinard.service
sudo loginctl enable-linger heuzef   # démarre les services de heuzef au boot, sans session ouverte
systemctl --user daemon-reload
systemctl --user enable --now pinard

# Base, fichiers statiques et compte administrateur
./deploy/deploy_django.sh
.venv/bin/python manage.py createsuperuser
```

Commandes utiles : `systemctl --user status pinard`, `journalctl --user -u pinard -f`.

## Feuille de route

- [x] Projet Django initialisé
- [ ] Modèles `Bouteille` et `Mouvement` + admin
- [ ] Galerie publique + filtres (couleur, millésime, domaine, prix)
- [ ] Mot de passe galerie (`ReglagesGalerie`, 15 tentatives max)
- [ ] Export PDF
- [x] Déploiement Gunicorn + sauvegarde de la base avant déploiement
- [ ] Tests

## Licence

Voir le fichier [LICENSE](LICENSE).
