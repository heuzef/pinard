from django import forms

from .models import Bouteille, ReglagesGalerie

# Tranches de prix : valeur dans l'URL -> (libellé, borne basse incluse, borne haute exclue).
# None : pas de borne. Une bouteille à 20 € est donc dans « De 20 à 50 € ».
TRANCHES_PRIX = {
    "moins-10": ("Moins de 10 €", None, 10),
    "10-20": ("De 10 à 20 €", 10, 20),
    "20-50": ("De 20 à 50 €", 20, 50),
    "50-100": ("De 50 à 100 €", 50, 100),
    "100-500": ("De 100 à 500 €", 100, 500),
    "500-plus": ("500 € et plus", 500, None),
}


def dans_tranche(prix, basse, haute):
    """Vrai si le prix est dans la tranche [basse, haute[."""
    return (basse is None or prix >= basse) and (haute is None or prix < haute)


class FiltresGalerie(forms.Form):
    """Filtres de la galerie, lus dans l'URL (?categorie=vin&couleur=rouge…).

    Tous les champs sont facultatifs : un champ vide ne filtre pas.
    """

    categorie = forms.ChoiceField(label="Catégorie", required=False)
    couleur = forms.ChoiceField(label="Couleur", required=False)
    # TypedChoiceField : la valeur reçue (texte) est convertie en entier par coerce
    millesime = forms.TypedChoiceField(label="Millésime", required=False, coerce=int, empty_value=None)
    domaine = forms.ChoiceField(label="Domaine", required=False)
    prix = forms.ChoiceField(label="Prix", required=False)

    def __init__(self, data, bouteilles):
        super().__init__(data)
        # Les listes ne proposent que les valeurs présentes dans la galerie.
        # order_by() est nécessaire avant distinct() : sans lui, le tri par défaut
        # du modèle (domaine, nom, millésime) s'ajouterait à la requête et produirait des doublons.
        def presentes(champ):
            return set(bouteilles.order_by(champ).values_list(champ, flat=True).distinct())

        categories = presentes("categorie")
        # Ordre de déclaration du modèle, pas l'ordre alphabétique
        self.fields["categorie"].choices = [("", "Toutes")] + [
            (valeur, libelle) for valeur, libelle in Bouteille.Categorie.choices if valeur in categories
        ]

        couleurs = presentes("couleur")
        # flatchoices : les choix groupés (Vin, Bière) mis à plat en une seule liste
        self.fields["couleur"].choices = [("", "Toutes")] + [
            (valeur, libelle)
            for valeur, libelle in Bouteille._meta.get_field("couleur").flatchoices
            if valeur in couleurs
        ]

        millesimes = sorted((m for m in presentes("millesime") if m is not None), reverse=True)
        self.fields["millesime"].choices = [("", "Tous")] + [(m, m) for m in millesimes]

        self.fields["domaine"].choices = [("", "Tous")] + [(d, d) for d in sorted(presentes("domaine"))]

        # Seulement les tranches qui contiennent au moins une bouteille (sans prix : écartées)
        prix = [p for p in presentes("prix") if p is not None]
        self.fields["prix"].choices = [("", "Tous")] + [
            (cle, libelle)
            for cle, (libelle, basse, haute) in TRANCHES_PRIX.items()
            if any(dans_tranche(p, basse, haute) for p in prix)
        ]

    def filtrer(self, bouteilles):
        """Applique les filtres remplis (à appeler après is_valid())."""
        donnees = self.cleaned_data
        if donnees["categorie"]:
            bouteilles = bouteilles.filter(categorie=donnees["categorie"])
        if donnees["couleur"]:
            bouteilles = bouteilles.filter(couleur=donnees["couleur"])
        if donnees["millesime"] is not None:
            bouteilles = bouteilles.filter(millesime=donnees["millesime"])
        if donnees["domaine"]:
            bouteilles = bouteilles.filter(domaine=donnees["domaine"])
        if donnees["prix"]:
            _, basse, haute = TRANCHES_PRIX[donnees["prix"]]
            # prix__gte : « supérieur ou égal », prix__lt : « strictement inférieur ».
            # Les bouteilles sans prix sont écartées.
            if basse is not None:
                bouteilles = bouteilles.filter(prix__gte=basse)
            if haute is not None:
                bouteilles = bouteilles.filter(prix__lt=haute)
        return bouteilles


class AccesGalerieForm(forms.Form):
    """Saisie du mot de passe de la galerie par un visiteur."""

    # strip=False : les espaces font partie du mot de passe, on ne les retire pas
    mot_de_passe = forms.CharField(label="Mot de passe", strip=False, widget=forms.PasswordInput)


class ReglagesGalerieForm(forms.ModelForm):
    """Formulaire de l'admin : le mot de passe se saisit en clair et n'est stocké que haché."""

    nouveau_mot_de_passe = forms.CharField(
        label="Nouveau mot de passe",
        required=False,
        strip=False,
        # render_value=False : le champ est toujours vide à l'affichage
        widget=forms.PasswordInput(render_value=False),
        help_text="Laisser vide pour conserver le mot de passe actuel.",
    )

    class Meta:
        model = ReglagesGalerie
        # Le champ haché n'est jamais modifiable directement
        fields = ["mot_de_passe_actif"]

    def clean(self):
        donnees = super().clean()
        mot_de_passe_connu = bool(donnees.get("nouveau_mot_de_passe") or self.instance.mot_de_passe)
        if donnees.get("mot_de_passe_actif") and not mot_de_passe_connu:
            self.add_error("nouveau_mot_de_passe", "Définir un mot de passe pour activer la protection.")
        return donnees

    def save(self, commit=True):
        reglages = super().save(commit=False)
        if self.cleaned_data["nouveau_mot_de_passe"]:
            reglages.definir_mot_de_passe(self.cleaned_data["nouveau_mot_de_passe"])
        if commit:
            reglages.save()
        return reglages
