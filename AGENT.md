# Gestion de cave à vin

## Contexte
Application web personnelle pour gérer une cave à vin.
- Le propriétaire gère son stock en privé.
- Une galerie publique, protégée ou non par un mot de passe partagé.
- Les visiteurs peuvent exporter la liste à jour en PDF, datée.

Priorité : simplicité. Un seul service, pas de dépendance superflue.

Important : initiation à Django, chaque commit doit être parfaitement compris avant d'être poussé, il faut donc avancer un commit à la fois pour s'assurer que la technologie est bien comprise. Avant chaque étape : proposer un plan court et attendre validation.

Suivi projet : Maintenir le README.md avant chaque push

## Stack
- Python 3.12+, Django 5.2 (LTS)
- SQLite, seule base de données (dossier `db/` du dépôt, contenu ignoré par git, avec les sauvegardes)
- Templates Django, pas de framework JS
- CSS léger sans build (Pico.css)
- PDF : WeasyPrint
- Gunicorn derrière un reverse proxy Caddy (déjà en place, HTTPS géré par Caddy).
  Ne pas générer de configuration Caddy.

Ne pas ajouter Redis, Celery, PostgreSQL ou Docker sans demande explicite.

## Domaine
- Production : https://pinard.heuzef.com
- Reverse proxy déjà opérationnel

# CI/CD
- Le developpement ce fait en local sur un environnement NixOS, un fichier shell.nix qui déploie les dépendances du requirements.txt et execute le serveur Django en local
- Chaque push déplois l'application en production
- Sauvegarde de la base avant chaque déploiement.

## Fonctionnalités

### Stock (privé)
- Accès propriétaire via l'auth Django, admin Django personnalisé.
- Modèle `Bouteille` : categorie (vin, bière, cidre, eau-de-vie, liqueur, autre), domaine (ou producteur), nom, couleur (obligatoire pour le vin et la bière, vide sinon), millesime, degre, quantite, prix, notes, photo, photo_contre_etiquette, visible_galerie.
- Modèle `Mouvement` : entree/sortie, date, quantite, commentaire.

### Galerie publique
- Liste des bouteilles visibles et en stock, en cartes avec photo et photo_contre_etiquette
- Filtres : categorie, couleur, millesime, domaine, prix.
- Mot de passe optionnel :
  - Activable dans l'admin (singleton `ReglagesGalerie`).
  - Stocké haché, accès mémorisé en session.
  - Limiter à 15 tentatives.

### Export PDF
- Bouton sur la galerie pour exporter la galerie visible avec en en-tête des pages une date d'export
- En-tête : Cave de Heuzef et Hongli + Date et heure de génération + N° de téléphone : 0631326654
- Regroupement par catégorie, puis couleur, puis domaine
- Fichier : `cave-heuzef-hongli-AAAA-MM-JJ.pdf`. Mêmes règles d'accès que la galerie.

## Dépendances système Debian : voir README.md

## Conventions
- Noms et commentaires en français.
- Tests : galerie avec/sans mot de passe, masquage des champs privés, PDF.
- Petits commits, un sujet par commit.
