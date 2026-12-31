"""Contrôle d'accès à la galerie quand elle est protégée par un mot de passe."""

from datetime import timedelta
from functools import wraps
from urllib.parse import urlencode

from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import ReglagesGalerie, TentativeAcces

# Clé sous laquelle la session mémorise l'accès
CLE_SESSION = "acces_galerie"

# Au-delà de TENTATIVES_MAX mots de passe incorrects en DUREE_BLOCAGE, une adresse IP
# est bloquée ; chaque échec compte pendant DUREE_BLOCAGE puis expire (fenêtre glissante)
TENTATIVES_MAX = 10
DUREE_BLOCAGE = timedelta(hours=1)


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


def adresse_ip(request):
    """Adresse IP du visiteur.

    En production, Caddy 1 (192.168.0.101) écrit l'IP réelle en tête de X-Forwarded-For,
    et Caddy 2 lui fait confiance (trusted_proxies) : Django reçoit « IP du visiteur,
    192.168.0.101 ». Gunicorn n'écoute que sur le réseau Docker : un visiteur ne peut
    pas le joindre directement avec un en-tête falsifié.
    En local, sans proxy, l'en-tête est absent : on prend l'adresse de connexion.
    """
    transmises = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if transmises:
        return transmises.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


def trop_de_tentatives(ip):
    depuis = timezone.now() - DUREE_BLOCAGE
    return TentativeAcces.objects.filter(ip=ip, date__gte=depuis).count() >= TENTATIVES_MAX


def noter_echec(ip):
    # Ménage au passage : les échecs expirés ne servent plus à rien
    TentativeAcces.objects.filter(date__lt=timezone.now() - DUREE_BLOCAGE).delete()
    TentativeAcces.objects.create(ip=ip)


def effacer_echecs(ip):
    TentativeAcces.objects.filter(ip=ip).delete()
