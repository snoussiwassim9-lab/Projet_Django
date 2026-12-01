from django.contrib import admin
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import include, path
from django.views.generic import RedirectView
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import DefaultRouter

from EntrepriseAPP.views import register
from ExpeditionAPP.api_views import ExpeditionViewSet
# from ExpeditionAPP.api_views import ExpeditionDetail, ExpeditionList  # version APIView (etape A2)
from VehiculeAPP.api_views import VehiculeViewSet
# from VehiculeAPP.api_views import VehiculeDetail, VehiculeList  # version APIView

router = DefaultRouter()
router.register('expeditions', ExpeditionViewSet)
router.register('vehicules', VehiculeViewSet)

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
    # Etape A2 (APIView) remplacee par le router (etape A3) :
    # path('api/expeditions/', ExpeditionList.as_view()),
    # path('api/expeditions/<int:pk>/', ExpeditionDetail.as_view()),
    # path('api/vehicules/', VehiculeList.as_view()),
    # path('api/vehicules/<int:pk>/', VehiculeDetail.as_view()),
    path('api/', include(router.urls)),

    # Authentification de l'API
    path('api-auth/', include('rest_framework.urls')),   # login/logout de la Browsable API (session)
    path('api/auth/token/', obtain_auth_token),           # POST username/password -> {"token": ...}
]
