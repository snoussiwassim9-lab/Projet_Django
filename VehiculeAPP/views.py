from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods
from django.views.generic import CreateView, UpdateView

from .forms import VehiculeForm
from .models import Vehicule


# ---------- Lecture (FBV) ----------

def liste_vehicules(request):
    vehicules = Vehicule.objects.select_related('entreprise').order_by('-created_at')
    return render(request, 'vehicule/list.html', {'vehicules': vehicules})


def detail_vehicule(request, pk):
    vehicule = get_object_or_404(Vehicule.objects.select_related('entreprise'), pk=pk)
    offres = (
        vehicule.offre_set
        .select_related('expedition', 'transporteur')
        .order_by('-date_proposition')
    )
    return render(request, 'vehicule/detail.html', {'vehicule': vehicule, 'offres': offres})


# ---------- Suppression protegee (FBV) : GET = confirmation, POST = suppression ----------

@login_required
@require_http_methods(['GET', 'POST'])
def supprimer_vehicule(request, pk):
    vehicule = get_object_or_404(Vehicule, pk=pk)
    if request.method == 'POST':
        vehicule.delete()
        messages.success(request, f"Vehicule {vehicule.immatriculation} supprime.")
        return redirect('vehicules:liste')
    return render(request, 'vehicule/delete.html', {
        'vehicule': vehicule,
        'nb_offres': vehicule.offre_set.count(),
    })


# ---------- Creation / modification (CBV + ModelForm) ----------

class VehiculeCreateView(LoginRequiredMixin, CreateView):
    model = Vehicule
    form_class = VehiculeForm
    template_name = 'vehicule/form.html'


class VehiculeUpdateView(LoginRequiredMixin, UpdateView):
    model = Vehicule
    form_class = VehiculeForm
    template_name = 'vehicule/form.html'
