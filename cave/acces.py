"""Contrôle d'accès à la galerie quand elle est protégée par un mot de passe."""

from functools import wraps
from urllib.parse import urlencode

from django.shortcuts import redirect
from django.urls import reverse
from django.utils.crypto import salted_hmac

from .models import ReglagesGalerie

# Clé sous laquelle la session mémorise l'accès
CLE_SESSION = "acces_galerie"


def empreinte(reglages):
    """Empreinte du mot de passe actuel, mémorisée dans la session du visiteur.

    Elle change avec le mot de passe : en définir un nouveau oblige tout le monde
    à le ressaisir. salted_hmac la dérive aussi de SECRET_KEY : la session ne
    contient jamais le mot de passe haché lui-même.
    """
    return salted_hmac(CLE_SESSION, reglages.mot_de_passe).hexdigest()


def acces_autorise(request, reglages):
    if not reglages.mot_de_passe_actif:
        return True
    # Le propriétaire, connecté à l'admin, n'a pas à saisir le mot de passe
    if request.user.is_staff:
        return True
    return request.session.get(CLE_SESSION) == empreinte(reglages)


def memoriser_acces(request, reglages):
    # Nouvel identifiant de session au moment où l'accès est accordé : un identifiant
    # obtenu avant (par un tiers, par exemple) ne donne pas accès (« fixation de session »)
    request.session.cycle_key()
    request.session[CLE_SESSION] = empreinte(reglages)


def acces_galerie_requis(vue):
    """Décorateur : renvoie vers la page du mot de passe si l'accès n'est pas encore accordé."""

    @wraps(vue)  # La vue décorée garde son nom et sa docstring
    def vue_protegee(request, *args, **kwargs):
        if acces_autorise(request, ReglagesGalerie.charger()):
            return vue(request, *args, **kwargs)
        # « suivant » : la page demandée (avec ses filtres), où revenir après le mot de passe
        parametres = urlencode({"suivant": request.get_full_path()})
        return redirect(f"{reverse('cave:acces')}?{parametres}")

    return vue_protegee
