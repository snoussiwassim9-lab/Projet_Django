import copy

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Value
from django.db.models.functions import Replace, Upper
from rest_framework import serializers

from .models import Vehicule


def normaliser_immatriculation(valeur):
    """' 123 tu 4567 ' -> '123TU4567' (sans espaces, en majuscules)."""
    return ''.join(valeur.split()).upper()


class VehiculeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehicule
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']

    # Regle de saisie propre a l'API : une meme plaque ecrite avec une autre
    # casse ou d'autres espaces est un doublon. unique=True (repris par DRF)
    # ne compare que la valeur exacte.
    def validate_immatriculation(self, value):
        immat = normaliser_immatriculation(value)
        doublons = (
            Vehicule.objects
            .annotate(immat_norm=Upper(Replace('immatriculation', Value(' '), Value(''))))
            .filter(immat_norm=immat)
        )
        if self.instance is not None:
            doublons = doublons.exclude(pk=self.instance.pk)
        if doublons.exists():
            raise serializers.ValidationError(
                f"Un vehicule immatricule {immat} existe deja."
            )
        return immat  # on enregistre la forme normalisee

    def validate(self, attrs):
        # Regles du modele (clean()) : on travaille sur une COPIE, jamais sur l'objet reel.
        # En PATCH, les champs absents de attrs gardent la valeur de self.instance.
        instance = copy.copy(self.instance) if self.instance else Vehicule()
        for field, value in attrs.items():
            setattr(instance, field, value)
        try:
            instance.clean()
        except DjangoValidationError as exc:
            detail = exc.message_dict if hasattr(exc, 'error_dict') else exc.messages
            raise serializers.ValidationError(detail)
        return attrs
