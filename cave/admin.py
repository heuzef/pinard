from django.contrib import admin

from .models import Bouteille


@admin.register(Bouteille)
class BouteilleAdmin(admin.ModelAdmin):
    # Colonnes de la liste des bouteilles
    list_display = [
        "domaine", "nom", "categorie", "couleur", "millesime", "quantite", "prix", "visible_galerie"
    ]
    # Liens vers la fiche de modification
    list_display_links = ["domaine", "nom"]
    # Case à cocher modifiable directement depuis la liste
    list_editable = ["visible_galerie"]
    # Filtres dans la colonne de droite
    list_filter = ["categorie", "couleur", "millesime", "visible_galerie"]
    # Champ de recherche en haut de la liste
    search_fields = ["domaine", "nom"]
