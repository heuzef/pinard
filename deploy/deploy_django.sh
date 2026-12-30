#!/bin/bash
# Déploiement de pinard, lancé par la GitHub Action à chaque push sur main.
# Les accolades obligent bash à lire tout le script avant de l'exécuter :
# sans elles, le « git pull » qui modifie ce fichier pourrait perturber la suite.
{
set -euo pipefail  # S'arrête à la première erreur
cd ~/GIT/pinard

# 1. Sauvegarde de la base avant toute modification (.backup est sûr même si Gunicorn tourne)
if [ -f db/pinard.sqlite3 ]; then
  sqlite3 db/pinard.sqlite3 ".backup 'db/backup-$(date +%Y-%m-%d-%H%M%S).sqlite3'"
  # Ne garde que les 10 sauvegardes les plus récentes
  ls -1t db/backup-*.sqlite3 | tail -n +11 | xargs -r rm --
fi

# 2. Récupération du code
git pull --ff-only

# 3. Dépendances Python dans le venv du projet
.venv/bin/pip install --quiet -r requirements.txt

# 4. Mise à jour du schéma de la base
.venv/bin/python manage.py migrate --noinput

# 5. Copie des fichiers statiques dans static/ (servi par Caddy)
.venv/bin/python manage.py collectstatic --noinput

# 6. Redémarrage de Gunicorn (service utilisateur)
export XDG_RUNTIME_DIR="/run/user/$(id -u)"  # Nécessaire pour systemctl --user via sudo -u
systemctl --user restart pinard

exit
}
