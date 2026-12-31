from django.shortcuts import render

from .models import Bouteille


def galerie(request):
    """Galerie publique : les bouteilles visibles et en stock."""
    # quantite__gt=0 : « quantité strictement supérieure à 0 » (lookup Django)
    bouteilles = Bouteille.objects.filter(visible_galerie=True, quantite__gt=0)
    # render() remplit le template avec ce dictionnaire (le « contexte ») et renvoie la page
    return render(request, "cave/galerie.html", {"bouteilles": bouteilles})
