from django.urls import path

from . import views

app_name = 'offres'

urlpatterns = [
    path('', views.liste_offres, name='liste'),
    path('nouvelle/', views.OffreCreateView.as_view(), name='creer'),
    path('<int:pk>/', views.detail_offre, name='detail'),
    path('<int:pk>/modifier/', views.OffreUpdateView.as_view(), name='modifier'),
    path('<int:pk>/supprimer/', views.supprimer_offre, name='supprimer'),
]
