from django.urls import path

from . import views

app_name = 'vehicules'

urlpatterns = [
    path('', views.liste_vehicules, name='liste'),
    path('nouveau/', views.VehiculeCreateView.as_view(), name='creer'),
    path('<int:pk>/', views.detail_vehicule, name='detail'),
    path('<int:pk>/modifier/', views.VehiculeUpdateView.as_view(), name='modifier'),
    path('<int:pk>/supprimer/', views.supprimer_vehicule, name='supprimer'),
]
