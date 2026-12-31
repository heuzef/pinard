from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme

from .acces import (
    acces_autorise,
    acces_galerie_requis,
    adresse_ip,
    effacer_echecs,
    memoriser_acces,
    noter_echec,
    trop_de_tentatives,
)
from .forms import AccesGalerieForm, FiltresGalerie
from .models import Bouteille, ReglagesGalerie


@acces_galerie_requis
def galerie(request):
    """Galerie publique : les bouteilles visibles et en stock, filtrables."""
    # quantite__gt=0 : « quantité strictement supérieure à 0 » (lookup Django)
    bouteilles = Bouteille.objects.filter(visible_galerie=True, quantite__gt=0)

    # Les filtres arrivent dans l'URL (request.GET) ; les listes sont construites
    # à partir de toute la galerie, avant filtrage
    filtres = FiltresGalerie(request.GET, bouteilles=bouteilles)
    # Valeur invalide dans l'URL (?millesime=abc) : on affiche tout, avec l'erreur sous le champ
    if filtres.is_valid():
        bouteilles = filtres.filtrer(bouteilles)

    # render() remplit le template avec ce dictionnaire (le « contexte ») et renvoie la page
    return render(request, "cave/galerie.html", {"bouteilles": bouteilles, "filtres": filtres})


def acces(request):
    """Page de saisie du mot de passe de la galerie."""
    reglages = ReglagesGalerie.charger()

    # Page où revenir ensuite. Elle vient de l'URL, donc du visiteur : on refuse toute
    # adresse vers un autre site (sinon un lien piégé pourrait rediriger ailleurs)
    suivant = request.POST.get("suivant") or request.GET.get("suivant", "")
    if not url_has_allowed_host_and_scheme(suivant, allowed_hosts={request.get_host()}):
        suivant = reverse("cave:galerie")

    if acces_autorise(request, reglages):
        return redirect(suivant)

    ip = adresse_ip(request)
    bloque = trop_de_tentatives(ip)

    # Formulaire rempli en POST, vide à la première visite (GET)
    formulaire = AccesGalerieForm(request.POST or None)
    # IP bloquée : le mot de passe n'est même pas vérifié, sinon on pourrait continuer à deviner
    if not bloque and formulaire.is_valid():
        if reglages.verifier_mot_de_passe(formulaire.cleaned_data["mot_de_passe"]):
            effacer_echecs(ip)
            memoriser_acces(request, reglages)
            return redirect(suivant)
        noter_echec(ip)
        formulaire.add_error("mot_de_passe", "Mot de passe incorrect.")
        # Le dernier échec autorisé bloque tout de suite
        bloque = trop_de_tentatives(ip)

    contexte = {"formulaire": formulaire, "suivant": suivant, "bloque": bloque}
    return render(request, "cave/acces.html", contexte)
