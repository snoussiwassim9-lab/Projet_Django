from django.urls import path

from . import views

app_name = 'entreprises'

urlpatterns = [
    path('', views.liste_entreprises, name='liste'),
    path('nouvelle/', views.EntrepriseCreateView.as_view(), name='creer'),
    path('profil/', views.profil, name='profil'),
    path('profil/modifier/', views.modifier_profil, name='modifier_profil'),
    path('profil/supprimer/', views.supprimer_profil, name='supprimer_profil'),
    path('<int:pk>/', views.detail_entreprise, name='detail'),
    path('<int:pk>/modifier/', views.EntrepriseUpdateView.as_view(), name='modifier'),
    path('<int:pk>/supprimer/', views.supprimer_entreprise, name='supprimer'),
]
