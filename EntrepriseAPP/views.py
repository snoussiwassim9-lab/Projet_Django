from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods
from django.views.generic import CreateView, UpdateView

from .forms import EntrepriseForm, ProfileForm, RegisterUserForm
from .models import Entreprise


# ---------- Entreprise : lecture (FBV) ----------

def liste_entreprises(request):
    entreprises = Entreprise.objects.select_related('gerant').order_by('rasion_social')
    return render(request, 'entreprise/list.html', {'entreprises': entreprises})


def detail_entreprise(request, pk):
    entreprise = get_object_or_404(Entreprise.objects.select_related('gerant'), pk=pk)
    return render(request, 'entreprise/detail.html', {
        'entreprise': entreprise,
        'expeditions': entreprise.expeditions.order_by('-created_at'),
        'vehicules': entreprise.vehicule_set.order_by('immatriculation'),
        'offres': (
            entreprise.offre_set
            .select_related('expedition', 'vehicule')
            .order_by('-date_proposition')
        ),
    })


# ---------- Entreprise : suppression protegee (FBV) ----------

@login_required
@require_http_methods(['GET', 'POST'])
def supprimer_entreprise(request, pk):
    entreprise = get_object_or_404(Entreprise, pk=pk)
    if request.method == 'POST':
        entreprise.delete()
        messages.success(request, f"Entreprise {entreprise.rasion_social} supprimee.")
        return redirect('entreprises:liste')
    return render(request, 'entreprise/delete.html', {
        'entreprise': entreprise,
        'nb_expeditions': entreprise.expeditions.count(),
        'nb_vehicules': entreprise.vehicule_set.count(),
        'nb_offres': entreprise.offre_set.count(),
    })


# ---------- Entreprise : creation / modification (CBV + ModelForm) ----------

class EntrepriseCreateView(LoginRequiredMixin, CreateView):
    model = Entreprise
    form_class = EntrepriseForm
    template_name = 'entreprise/form.html'


class EntrepriseUpdateView(LoginRequiredMixin, UpdateView):
    model = Entreprise
    form_class = EntrepriseForm
    template_name = 'entreprise/form.html'


# ---------- Comptes utilisateurs ----------

@require_http_methods(['GET', 'POST'])
def register(request):
    if request.method == 'POST':
        form = RegisterUserForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Compte cree, vous pouvez vous connecter.")
            return redirect('login')
    else:
        form = RegisterUserForm()
    return render(request, 'register.html', {'form': form})


@login_required
def profil(request):
    entreprise = Entreprise.objects.filter(gerant=request.user).first()
    return render(request, 'profil.html', {'entreprise': entreprise})


@login_required
@require_http_methods(['GET', 'POST'])
def modifier_profil(request):
    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profil mis a jour.")
            return redirect('entreprises:profil')
    else:
        form = ProfileForm(instance=request.user)
    return render(request, 'profil_form.html', {'form': form})


@login_required
@require_http_methods(['GET', 'POST'])
def supprimer_profil(request):
    entreprise = Entreprise.objects.filter(gerant=request.user).first()
    if request.method == 'POST':
        if request.POST.get('confirm_delete') != 'yes':
            return render(request, 'profil_delete.html', {
                'entreprise': entreprise,
                'erreur': "Cochez la case pour confirmer la suppression.",
            }, status=400)
        request.user.delete()
        logout(request)
        return redirect('login')
    return render(request, 'profil_delete.html', {'entreprise': entreprise})
