from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Entreprise, Utilisateur

# un utilisateur ne peut pas se donner lui-meme le role admin
ROLES_PUBLICS = [('c', 'Chargeur'), ('t', 'Transporteur')]


class EntrepriseForm(forms.ModelForm):
    class Meta:
        model = Entreprise
        fields = ['rasion_social', 'matricule_fiscal', 'adresse', 'type_entreprise', 'gerant']
        labels = {
            'rasion_social': 'Raison sociale',
            'matricule_fiscal': 'Matricule fiscal',
            'type_entreprise': "Type d'entreprise",
            'gerant': 'Gerant',
        }
        widgets = {'adresse': forms.Textarea(attrs={'rows': 3})}


class RegisterUserForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Utilisateur
        fields = ('username', 'email', 'telephone', 'role')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['role'].choices = ROLES_PUBLICS


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Utilisateur
        fields = ('username', 'first_name', 'last_name', 'email', 'telephone', 'role')
        labels = {
            'username': "Nom d'utilisateur",
            'email': 'Adresse e-mail',
            'telephone': 'Telephone',
            'role': 'Profil professionnel',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.role != 'admin':
            self.fields['role'].choices = ROLES_PUBLICS
