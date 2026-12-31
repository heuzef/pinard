from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.shortcuts import redirect
from django.urls import reverse

from .forms import ReglagesGalerieForm
from .models import Bouteille, Mouvement, ReglagesGalerie, TentativeAcces


class MouvementFormSet(forms.BaseInlineFormSet):
    """Vérifie le tableau des mouvements dans son ensemble, avant tout enregistrement."""

    def clean(self):
        super().clean()
        if any(self.errors):
            return  # Erreurs déjà signalées ligne par ligne
        # Le tableau affiche tous les mouvements de la bouteille :
        # le stock final est la somme des lignes conservées
        stock = 0
        for form in self.forms:
            donnees = form.cleaned_data
            # Ligne vide non remplie, ou ligne cochée « Supprimer »
            if not donnees or donnees.get("DELETE"):
                continue
            if donnees["type"] == Mouvement.Type.ENTREE:
                stock += donnees["quantite"]
            else:
                stock -= donnees["quantite"]
        if stock < 0:
            # Erreur générale du tableau, affichée au-dessus de celui-ci
            raise ValidationError(
                f"Stock insuffisant : les sorties dépassent les entrées de {-stock} bouteille(s)."
            )


class MouvementInline(admin.TabularInline):
    """Historique des mouvements, en tableau dans la fiche d'une bouteille."""

    model = Mouvement
    formset = MouvementFormSet
    fields = ["date", "type", "quantite", "commentaire"]
    # Une ligne vide pour saisir un nouveau mouvement
    extra = 1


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
    # La quantité découle des mouvements : affichée mais non modifiable
    readonly_fields = ["quantite"]
    inlines = [MouvementInline]

    def save_related(self, request, form, formsets, change):
        # Enregistre d'abord les lignes du tableau (ajouts, modifications, suppressions),
        # puis recalcule le stock une seule fois, sur l'état final
        super().save_related(request, form, formsets, change)
        form.instance.recalculer_quantite()


@admin.register(Mouvement)
class MouvementAdmin(admin.ModelAdmin):
    """Journal de tous les mouvements, en consultation seule.

    Les mouvements se saisissent depuis la fiche de leur bouteille,
    seul endroit où le stock est vérifié puis recalculé.
    """

    list_display = ["date", "type", "quantite", "bouteille", "commentaire"]
    list_filter = ["type", "date"]
    # Recherche à travers la clé étrangère : bouteille__domaine = champ domaine de la bouteille liée
    search_fields = ["bouteille__domaine", "bouteille__nom", "commentaire"]
    # Navigation par année, mois, jour au-dessus de la liste
    date_hierarchy = "date"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ReglagesGalerie)
class ReglagesGalerieAdmin(admin.ModelAdmin):
    form = ReglagesGalerieForm
    # nouveau_mot_de_passe vient du formulaire, mot_de_passe_defini de la méthode ci-dessous
    fields = ["mot_de_passe_actif", "nouveau_mot_de_passe", "mot_de_passe_defini"]
    readonly_fields = ["mot_de_passe_defini"]

    @admin.display(boolean=True, description="Mot de passe défini")
    def mot_de_passe_defini(self, reglages):
        return bool(reglages.mot_de_passe)

    def changelist_view(self, request, extra_context=None):
        # Pas de liste pour un singleton : on ouvre directement sa fiche
        reglages = ReglagesGalerie.charger()
        return redirect(reverse("admin:cave_reglagesgalerie_change", args=[reglages.pk]))

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(TentativeAcces)
class TentativeAccesAdmin(admin.ModelAdmin):
    """Mots de passe incorrects récents ; supprimer ceux d'une IP la débloque."""

    list_display = ["ip", "date"]
    list_filter = ["date"]
    search_fields = ["ip"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
