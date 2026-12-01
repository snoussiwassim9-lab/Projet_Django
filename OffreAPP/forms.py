from django import forms

from EntrepriseAPP.models import Entreprise
from VehiculeAPP.models import Vehicule
from .models import Offre


class OffreForm(forms.ModelForm):
    class Meta:
        model = Offre
        # date_proposition est remplie automatiquement (auto_now_add)
        fields = ['expedition', 'transporteur', 'vehicule', 'prix', 'delai_jours', 'statut']
        labels = {
            'prix': 'Prix (TND)',
            'delai_jours': 'Delai (jours)',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['transporteur'].queryset = Entreprise.objects.filter(type_entreprise='t')
        self.fields['vehicule'].queryset = Vehicule.objects.select_related('entreprise')

    def clean(self):
        cleaned_data = super().clean()
        transporteur = cleaned_data.get('transporteur')
        vehicule = cleaned_data.get('vehicule')
        if transporteur and vehicule and vehicule.entreprise_id != transporteur.id:
            self.add_error('vehicule', "Ce vehicule n'appartient pas au transporteur choisi.")
        return cleaned_data
