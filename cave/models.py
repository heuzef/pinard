from django.contrib.auth.hashers import check_password, make_password
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q, Sum
from django.utils import timezone


class Bouteille(models.Model):
    """Une référence de la cave : un même produit, un même millésime."""

    # Choix possibles : valeur stockée en base, puis libellé affiché
    class Categorie(models.TextChoices):
        VIN = "vin", "Vin"
        BIERE = "biere", "Bière"
        CIDRE = "cidre", "Cidre"
        EAU_DE_VIE = "eau_de_vie", "Eau-de-vie"
        LIQUEUR = "liqueur", "Liqueur"
        AUTRE = "autre", "Autre"

    class CouleurVin(models.TextChoices):
        ROUGE = "rouge", "Rouge"
        BLANC = "blanc", "Blanc"
        ROSE = "rose", "Rosé"
        EFFERVESCENT = "effervescent", "Effervescent"
        ORANGE = "orange", "Orange"

    class CouleurBiere(models.TextChoices):
        BLONDE = "blonde", "Blonde"
        BLANCHE = "blanche", "Blanche"
        AMBREE = "ambree", "Ambrée"
        BRUNE = "brune", "Brune"
        NOIRE = "noire", "Noire"

    # Couleurs autorisées pour chaque catégorie ; les autres catégories n'en ont pas
    COULEURS_PAR_CATEGORIE = {
        Categorie.VIN: CouleurVin,
        Categorie.BIERE: CouleurBiere,
    }

    categorie = models.CharField(
        "catégorie", max_length=20, choices=Categorie.choices, default=Categorie.VIN
    )
    domaine = models.CharField("domaine / producteur", max_length=200)
    nom = models.CharField("nom", max_length=200)
    # Choix groupés : la liste déroulante de l'admin affiche un groupe par catégorie
    couleur = models.CharField(
        "couleur",
        max_length=20,
        blank=True,
        choices=[("Vin", CouleurVin.choices), ("Bière", CouleurBiere.choices)],
    )
    # Facultatif : beaucoup de produits (effervescents, spiritueux…) n'ont pas de millésime
    millesime = models.PositiveSmallIntegerField("millésime", null=True, blank=True)
    degre = models.DecimalField(
        "degré (% vol.)",
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    quantite = models.PositiveIntegerField("quantité", default=0)
    prix = models.DecimalField("prix (€)", max_digits=7, decimal_places=2, null=True, blank=True)
    # Notes privées : jamais affichées dans la galerie
    notes = models.TextField("notes", blank=True)
    # Fichiers rangés dans MEDIA_ROOT/bouteilles/
    photo = models.ImageField("photo", upload_to="bouteilles/", blank=True)
    photo_contre_etiquette = models.ImageField(
        "photo de la contre-étiquette", upload_to="bouteilles/", blank=True
    )
    # Visible par défaut : décocher pour retirer une bouteille de la galerie
    visible_galerie = models.BooleanField("visible dans la galerie", default=True)

    class Meta:
        verbose_name = "bouteille"
        verbose_name_plural = "bouteilles"
        ordering = ["domaine", "nom", "millesime"]

    def __str__(self):
        texte = f"{self.domaine} – {self.nom}"
        if self.millesime:
            texte += f" {self.millesime}"
        return texte

    def clean(self):
        """Vérifie que la couleur correspond à la catégorie (appelée par les formulaires de l'admin)."""
        couleurs = self.COULEURS_PAR_CATEGORIE.get(self.categorie)
        if couleurs is None:
            if self.couleur:
                raise ValidationError({"couleur": "Cette catégorie n'a pas de couleur : laisser vide."})
        elif self.couleur not in couleurs.values:
            raise ValidationError(
                {"couleur": f"Choisir une couleur de {self.get_categorie_display().lower()}."}
            )

    def recalculer_quantite(self):
        """Met à jour le champ quantite à partir de l'historique : entrées moins sorties."""
        # Une seule requête SQL : deux sommes filtrées, None s'il n'y a aucun mouvement
        totaux = self.mouvements.aggregate(
            entrees=Sum("quantite", filter=Q(type=Mouvement.Type.ENTREE)),
            sorties=Sum("quantite", filter=Q(type=Mouvement.Type.SORTIE)),
        )
        self.quantite = (totaux["entrees"] or 0) - (totaux["sorties"] or 0)
        # update_fields : n'écrit que cette colonne en base
        self.save(update_fields=["quantite"])


class Mouvement(models.Model):
    """Une entrée ou une sortie de bouteilles ; le stock de la bouteille en découle.

    Les mouvements se saisissent depuis la fiche de la bouteille dans l'admin :
    c'est là que le stock est vérifié puis recalculé (voir cave/admin.py).
    """

    class Type(models.TextChoices):
        ENTREE = "entree", "Entrée"
        SORTIE = "sortie", "Sortie"

    # related_name : depuis une bouteille, ses mouvements sont dans bouteille.mouvements
    # CASCADE : supprimer une bouteille supprime aussi son historique
    bouteille = models.ForeignKey(
        Bouteille, on_delete=models.CASCADE, related_name="mouvements", verbose_name="bouteille"
    )
    type = models.CharField("type", max_length=10, choices=Type.choices)
    # timezone.localdate sans parenthèses : Django l'appelle à chaque création,
    # avec parenthèses la date serait figée au démarrage du serveur
    date = models.DateField("date", default=timezone.localdate)
    quantite = models.PositiveIntegerField("quantité", validators=[MinValueValidator(1)])
    commentaire = models.CharField("commentaire", max_length=200, blank=True)

    class Meta:
        verbose_name = "mouvement"
        verbose_name_plural = "mouvements"
        # Les plus récents d'abord
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.get_type_display()} de {self.quantite} – {self.bouteille}"


class ReglagesGalerie(models.Model):
    """Réglages de la galerie publique : une seule ligne en base (singleton).

    Toujours y accéder par ReglagesGalerie.charger().
    """

    mot_de_passe_actif = models.BooleanField("protéger la galerie par un mot de passe", default=False)
    # Haché par Django (algorithme, sel et empreinte), jamais en clair ; vide tant qu'aucun n'est défini
    mot_de_passe = models.CharField("mot de passe (haché)", max_length=128, blank=True)

    class Meta:
        verbose_name = "réglages de la galerie"
        verbose_name_plural = "réglages de la galerie"

    def __str__(self):
        return "Réglages de la galerie"

    def save(self, *args, **kwargs):
        # Singleton : toujours la ligne n° 1, un second enregistrement la met à jour
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def charger(cls):
        """Renvoie les réglages, créés avec les valeurs par défaut s'ils n'existent pas encore."""
        reglages, _ = cls.objects.get_or_create(pk=1)
        return reglages

    def definir_mot_de_passe(self, mot_de_passe_clair):
        self.mot_de_passe = make_password(mot_de_passe_clair)

    def verifier_mot_de_passe(self, mot_de_passe_clair):
        # check_password hache la saisie avec le même sel et compare les empreintes
        return bool(self.mot_de_passe) and check_password(mot_de_passe_clair, self.mot_de_passe)


class TentativeAcces(models.Model):
    """Un mot de passe de galerie incorrect, pour limiter les essais par adresse IP."""

    ip = models.GenericIPAddressField("adresse IP")
    date = models.DateTimeField("date", default=timezone.now)

    class Meta:
        verbose_name = "tentative d'accès incorrecte"
        verbose_name_plural = "tentatives d'accès incorrectes"
        ordering = ["-date"]

    def __str__(self):
        return f"{self.ip} – {self.date:%d/%m/%Y %H:%M}"
