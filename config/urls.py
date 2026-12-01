from django.contrib import admin
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import include, path
from django.views.generic import RedirectView

from EntrepriseAPP.views import register
from ExpeditionAPP.api_views import ExpeditionDetail, ExpeditionList

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', RedirectView.as_view(pattern_name='expeditions:liste'), name='accueil'),
    path('expeditions/', include('ExpeditionAPP.urls')),
    path('vehicules/', include('VehiculeAPP.urls')),
    path('offres/', include('OffreAPP.urls')),
    path('entreprises/', include('EntrepriseAPP.urls')),
    path('login/', LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('register/', register, name='register'),

    # API REST (DRF)
    path('api/expeditions/', ExpeditionList.as_view()),
    path('api/expeditions/<int:pk>/', ExpeditionDetail.as_view()),
]
