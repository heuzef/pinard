from django.urls import path

from . import views

# Espace de noms : dans les templates, on écrit {% url 'cave:galerie' %}
app_name = "cave"

urlpatterns = [
    path("", views.galerie, name="galerie"),
    path("acces/", views.acces, name="acces"),
]
