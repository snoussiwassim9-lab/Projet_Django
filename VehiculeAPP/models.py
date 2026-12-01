from django.db import models
from django.urls import reverse
from EntrepriseAPP.models import Entreprise
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator

# Create your models here.
class Vehicule(models.Model):
    immatriculation=models.CharField(max_length=200,unique=True)
    type_vehicule=models.CharField(max_length=50,choices = [('A','A'),('B','B')],default='B')
    Disponible=models.BooleanField(default=False)
    capacite_kg = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    entreprise = models.ForeignKey(Entreprise,on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.immatriculation} ({self.entreprise})"

    def clean(self):
        super().clean()
        # regle metier : un vehicule appartient forcement a une entreprise de transport
        if self.entreprise_id and self.entreprise.type_entreprise != 't':
            raise ValidationError({
                'entreprise': "Un vehicule ne peut appartenir qu'a une entreprise transporteur."})

    def get_absolute_url(self):
        return reverse('vehicules:detail', args=[self.pk])
