# Vues de l'API REST (DRF), separees des vues MVT de views.py
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from config.permissions import IsChargeur, IsOwnerEntrepriseOrAdmin

from .models import Expedition
from .serializers import ExpeditionSerializer


class ExpeditionList(APIView):
    def get(self, request):
        expeditions = Expedition.objects.all()
        serializer = ExpeditionSerializer(expeditions, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = ExpeditionSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ExpeditionDetail(APIView):
    def get_object(self, pk):
        return get_object_or_404(Expedition, pk=pk)

    def get(self, request, pk):
        serializer = ExpeditionSerializer(self.get_object(pk))
        return Response(serializer.data)

    def put(self, request, pk):
        # remplacement complet : tous les champs obligatoires doivent etre fournis
        serializer = ExpeditionSerializer(self.get_object(pk), data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, pk):
        # partial=True : seuls les champs envoyes sont valides et modifies
        serializer = ExpeditionSerializer(self.get_object(pk), data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        self.get_object(pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ---------- Etape A3 : meme ressource en ModelViewSet (6 actions CRUD) ----------
class ExpeditionViewSet(viewsets.ModelViewSet):
    queryset = Expedition.objects.all()
    serializer_class = ExpeditionSerializer

    def get_permissions(self):
        # Matrice des droits :
        #   lecture                         -> tout utilisateur authentifie
        #   creation                        -> chargeur
        #   modification / suppression      -> chargeur proprietaire, ou admin
        if self.action == 'create':
            return [IsAuthenticated(), IsChargeur()]
        if self.action in ('update', 'partial_update', 'destroy'):
            # has_object_permission est appelee par self.get_object()
            return [IsAuthenticated(), IsOwnerEntrepriseOrAdmin()]
        return [IsAuthenticated()]
