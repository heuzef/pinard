from django.shortcuts import render

from .forms import FiltresGalerie
from .models import Bouteille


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
