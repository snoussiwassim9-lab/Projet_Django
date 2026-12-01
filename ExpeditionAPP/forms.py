from django import forms

from EntrepriseAPP.models import Entreprise
from .models import Expedition


class ExpeditionForm(forms.ModelForm):
    class Meta:
        model = Expedition
        # reference est generee automatiquement dans Expedition.save()
        fields = ['entreprise', 'ville_depart', 'ville_arrive', 'poids_kg',
                  'date_souhaitee', 'description', 'statut']
        labels = {
            'ville_depart': 'Ville de depart',
            'ville_arrive': "Ville d'arrivee",
            'poids_kg': 'Poids (kg)',
            'date_souhaitee': 'Date souhaitee',
        }
        widgets = {
            'date_souhaitee': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'description': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # seule une entreprise de type chargeur peut creer une expedition
        self.fields['entreprise'].queryset = Entreprise.objects.filter(type_entreprise='c')
