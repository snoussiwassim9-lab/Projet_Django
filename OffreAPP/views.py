from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods
from django.views.generic import CreateView, UpdateView

from .forms import OffreForm
from .models import Offre


# ---------- Lecture (FBV) ----------

def liste_offres(request):
    offres = (
        Offre.objects
        .select_related('expedition', 'transporteur', 'vehicule')
        .order_by('-date_proposition', '-created_at')
    )
    return render(request, 'offre/list.html', {'offres': offres})


def detail_offre(request, pk):
    offre = get_object_or_404(
        Offre.objects.select_related('expedition__entreprise', 'transporteur', 'vehicule'),
        pk=pk,
    )
    return render(request, 'offre/detail.html', {'offre': offre})


# ---------- Suppression protegee (FBV) : GET = confirmation, POST = suppression ----------

@login_required
@require_http_methods(['GET', 'POST'])
def supprimer_offre(request, pk):
    offre = get_object_or_404(Offre.objects.select_related('expedition'), pk=pk)
    if request.method == 'POST':
        offre.delete()
        messages.success(request, "Offre supprimee.")
        return redirect('offres:liste')
    return render(request, 'offre/delete.html', {'offre': offre})


# ---------- Creation / modification (CBV + ModelForm) ----------

class OffreCreateView(LoginRequiredMixin, CreateView):
    model = Offre
    form_class = OffreForm
    template_name = 'offre/form.html'

    def get_initial(self):
        # /offres/nouvelle/?expedition=<id> pre-remplit l'expedition
        initial = super().get_initial()
        if 'expedition' in self.request.GET:
            initial['expedition'] = self.request.GET['expedition']
        return initial


class OffreUpdateView(LoginRequiredMixin, UpdateView):
    model = Offre
    form_class = OffreForm
    template_name = 'offre/form.html'
