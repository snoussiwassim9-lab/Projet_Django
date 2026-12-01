from django import forms

from EntrepriseAPP.models import Entreprise
from .models import Vehicule


class VehiculeForm(forms.ModelForm):
    class Meta:
        model = Vehicule
        fields = ['immatriculation', 'type_vehicule', 'capacite_kg', 'Disponible', 'entreprise']
        labels = {
            'type_vehicule': 'Type de vehicule',
            'capacite_kg': 'Capacite (kg)',
            'Disponible': 'Disponible',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # un vehicule appartient a une entreprise de transport
        self.fields['entreprise'].queryset = Entreprise.objects.filter(type_entreprise='t')
