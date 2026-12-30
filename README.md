[![.github/workflows/workflows.yml](https://github.com/heuzef/pinard/actions/workflows/workflows.yml/badge.svg)](https://github.com/heuzef/pinard/actions/workflows/workflows.yml)

# pinard
On 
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
- [ ] Galerie publique + filtres (catégorie, couleur, millésime, domaine, prix)
- [ ] Mot de passe galerie (`ReglagesGalerie`, 15 tentatives max)
- [ ] Export PDF
- [x] Déploiement Gunicorn + sauvegarde de la base avant déploiement
- [ ] Tests

### Points à traiter

**Sécurité HTTPS** (avertissements de `python manage.py check --deploy` en production) :

- [ ] `SESSION_COOKIE_SECURE` et `CSRF_COOKIE_SECURE` (W012, W016) : à activer en production (`True` quand `DEBUG=False`), les cookies ne circuleront alors qu'en HTTPS.
- [ ] `SECURE_SSL_REDIRECT` (W008) : Caddy reçoit le site en HTTP (`pinard.heuzef.com:80`), le HTTPS est terminé en amont. Activer ce réglage côté Django sans `SECURE_PROXY_SSL_HEADER` provoquerait une boucle de redirections : il faut d'abord identifier qui termine le HTTPS et laisser ce dernier rediriger HTTP → HTTPS, puis taire l'avertissement.
- [ ] `SECURE_HSTS_SECONDS` (W004) : HSTS force le navigateur à n'utiliser que le HTTPS, et ce choix est difficile à annuler. À définir à un seul endroit (proxy ou Django), en commençant par une durée courte (1 heure) avant de l'allonger.

**Pipeline CI/CD** :

- [ ] Ajouter une étape de vérification avant le déploiement dans le workflow (`check`, `makemigrations --check`, `test`) : ne déployer que si elle réussit.
- [ ] Figer la version de `appleboy/ssh-action` (tag ou hash de commit) au lieu de `@master`.
- [ ] Empêcher deux déploiements simultanés (`concurrency:` dans le workflow).

**Données** :

- [ ] Sauvegarder aussi `media/` (photos) avant chaque déploiement, dès l'étape des modèles.
- [ ] Copier régulièrement les sauvegardes de `db/` vers une autre machine (elles sont aujourd'hui sur le même disque que la base).

**Divers** :

- [ ] Reprendre le script analytics de `index.html` dans le template de base Django, puis supprimer `index.html` (étape galerie).
- [ ] Ne jamais réutiliser la clé secrète générée par `startproject` : elle figure dans l'historique git (commit `827d507`).

## Licence

Voir le fichier [LICENSE](LICENSE).
