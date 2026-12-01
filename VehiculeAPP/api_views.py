# Vues de l'API REST (DRF), separees des vues MVT de views.py
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Vehicule
from .serializers import VehiculeSerializer


class VehiculeList(APIView):
    def get(self, request):
        vehicules = Vehicule.objects.select_related('entreprise')
        serializer = VehiculeSerializer(vehicules, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = VehiculeSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class VehiculeDetail(APIView):
    def get_object(self, pk):
        return get_object_or_404(Vehicule, pk=pk)

    def get(self, request, pk):
        serializer = VehiculeSerializer(self.get_object(pk))
        return Response(serializer.data)

    def put(self, request, pk):
        # remplacement complet : tous les champs obligatoires doivent etre fournis
        serializer = VehiculeSerializer(self.get_object(pk), data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, pk):
        # partial=True : seuls les champs envoyes sont valides et modifies
        serializer = VehiculeSerializer(self.get_object(pk), data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        self.get_object(pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ---------- Meme ressource en ModelViewSet (6 actions CRUD) ----------
class VehiculeViewSet(viewsets.ModelViewSet):
    queryset = Vehicule.objects.select_related('entreprise')
    serializer_class = VehiculeSerializer
