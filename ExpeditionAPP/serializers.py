import copy
from datetime import date

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from django.core.validators import MinValueValidator

from .models import Expedition

# DRF transforme le MinValueValidator du modele en son propre controle `min_value`
# et perd le message personnalise : on reprend le message DEPUIS le modele
# (la regle et son texte restent ecrits une seule fois, dans models.py).
_POIDS_MIN_MESSAGE = next(
    v.message for v in Expedition._meta.get_field('poids_kg').validators
    if isinstance(v, MinValueValidator)
)


class ExpeditionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expedition
        fields = '__all__'
        # entreprise : deduite de l'utilisateur authentifie (perform_create), jamais du client
        read_only_fields = ['reference', 'entreprise', 'created_at', 'updated_at']
        extra_kwargs = {'poids_kg': {'error_messages': {'min_value': _POIDS_MIN_MESSAGE}}}

    # c) Regle de saisie propre a l'API : pas de date dans le passe.
    #    Elle n'est pas dans le modele : une ancienne expedition doit rester
    #    modifiable depuis l'admin.
    def validate_date_souhaitee(self, value):
        if value < date.today():
            raise serializers.ValidationError(
                "La date souhaitee ne peut pas etre dans le passe."
            )
        return value

    def validate(self, attrs):
        # c) Villes de depart et d'arrivee differentes (casse et espaces ignores).
        #    En PATCH, un champ absent de attrs garde la valeur de self.instance.
        depart = attrs.get('ville_depart', getattr(self.instance, 'ville_depart', ''))
        arrivee = attrs.get('ville_arrive', getattr(self.instance, 'ville_arrive', ''))
        if depart and arrivee and depart.strip().casefold() == arrivee.strip().casefold():
            raise serializers.ValidationError({
                'ville_arrive': "La ville d'arrivee doit etre differente de la ville de depart."
            })

        # b) Regles du modele (clean()) : on travaille sur une COPIE, jamais sur l'objet reel.
        instance = copy.copy(self.instance) if self.instance else Expedition()
        for field, value in attrs.items():
            setattr(instance, field, value)
        try:
            instance.clean()
        except DjangoValidationError as exc:
            # erreurs par champ si disponibles, sinon liste de messages -> 400
            detail = exc.message_dict if hasattr(exc, 'error_dict') else exc.messages
            raise serializers.ValidationError(detail)
        return attrs
