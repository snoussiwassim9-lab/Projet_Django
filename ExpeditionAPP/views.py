from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods
from django.views.generic import CreateView, UpdateView

from .forms import ExpeditionForm
from .models import Expedition


def home(request):
    return HttpResponse("<h1>Welcome to TransConnect</h1>")


def welcome(request, name):
    return HttpResponse(f"hello {name} ")


# ---------- Lecture (FBV) ----------

def liste_expeditions(request):
    """Par defaut : expeditions publiees. ?statut=tous|e|a|p pour filtrer."""
    statut = request.GET.get('statut', 'p')
    expeditions = Expedition.objects.select_related('entreprise').order_by('-created_at')
    if statut != 'tous':
        expeditions = expeditions.filter(statut=statut)
    return render(request, 'expedition/list.html', {
        'expeditions': expeditions,
        'statut_courant': statut,
        'statuts': Expedition._meta.get_field('statut').choices,
    })


def detail_expedition(request, reference):
    expedition = get_object_or_404(
        Expedition.objects.select_related('entreprise'), reference=reference
    )
    offres = (
        expedition.offre_set
        .select_related('transporteur', 'vehicule')
        .order_by('-date_proposition')
    )
    return render(request, 'expedition/detail.html', {
        'expedition': expedition,
        'offres': offres,
    })


# ---------- Suppression protegee (FBV) ----------
# GET  -> page de confirmation (aucune modification)
# POST -> suppression effective
@login_required
@require_http_methods(['GET', 'POST'])
def supprimer_expedition(request, reference):
    expedition = get_object_or_404(Expedition, reference=reference)
    if request.method == 'POST':
        expedition.delete()
        messages.success(request, f"Expedition {reference} supprimee.")
        return redirect('expeditions:liste')
    return render(request, 'expedition/delete.html', {'expedition': expedition})


# ---------- Creation / modification (CBV + ModelForm) ----------

class ExpeditionCreateView(LoginRequiredMixin, CreateView):
    model = Expedition
    form_class = ExpeditionForm
    template_name = 'expedition/form.html'

    def get_success_url(self):
        messages.success(self.request, "Expedition creee.")
        return self.object.get_absolute_url()


class ExpeditionUpdateView(LoginRequiredMixin, UpdateView):
    model = Expedition
    form_class = ExpeditionForm
    template_name = 'expedition/form.html'
    slug_field = 'reference'
    slug_url_kwarg = 'reference'

    def get_success_url(self):
        messages.success(self.request, "Expedition modifiee.")
        return self.object.get_absolute_url()
