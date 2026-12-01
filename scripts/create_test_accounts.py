"""Cree (ou met a jour) les comptes de test du workshop Securite.

usage : uv run python scripts/create_test_accounts.py

Les mots de passe ne sont JAMAIS ecrits dans le depot : ils sont lus dans le
fichier .env (ignore par git). S'ils n'existent pas encore, ils sont generes
aleatoirement et ajoutes a .env.
"""
import os
import secrets
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django  # noqa: E402
from dotenv import dotenv_values  # noqa: E402

django.setup()

from django.db import transaction  # noqa: E402

from EntrepriseAPP.models import Entreprise, Utilisateur  # noqa: E402

ENV_FILE = BASE_DIR / '.env'

# username -> (role, email, entreprise : (raison sociale, type, matricule, adresse) ou None)
COMPTES = {
    'chargeur_a': ('c', 'chargeur.a@gmail.com',
                   ('Carthage Ceramique SARL', 'c', '4567890DAM003',
                    'Zone industrielle de Ben Arous, 2013 Ben Arous, Tunisie')),
    'chargeur_b': ('c', 'chargeur.b@gmail.com',
                   ('Medjerda Agro', 'c', '2345678BNP001',
                    'Route de Beja km 4, Medjez el Bab 9070, Tunisie')),
    'transporteur_a': ('t', 'transporteur.a@gmail.com',
                       ('Cap Bon Logistique', 't', '5678901EBC004',
                        'Avenue Habib Bourguiba, 8000 Nabeul, Tunisie')),
    'transporteur_b': ('t', 'transporteur.b@gmail.com',
                       ('Sahel Transport', 't', '3456789CPE002',
                        'Zone industrielle Sidi Abdelhamid, Sousse 4061')),
    'admin_a': ('admin', 'admin.a@gmail.com', None),
}


def mot_de_passe(username):
    """Lit le mot de passe dans .env, ou le genere et l'ajoute a .env."""
    cle = f'TEST_PASSWORD_{username.upper()}'
    valeurs = dotenv_values(ENV_FILE) if ENV_FILE.exists() else {}
    if valeurs.get(cle):
        return valeurs[cle]
    mdp = secrets.token_urlsafe(12)
    with ENV_FILE.open('a', encoding='utf-8') as f:
        f.write(f'{cle}={mdp}\n')
    return mdp


@transaction.atomic
def main():
    for username, (role, email, info_entreprise) in COMPTES.items():
        user = Utilisateur.objects.filter(username=username).first() or Utilisateur(username=username)
        user.email = email
        user.role = role
        user.is_staff = user.is_superuser = (role == 'admin')  # admin_a peut aussi utiliser /admin/
        user.set_password(mot_de_passe(username))
        user.save()  # Utilisateur.save() appelle full_clean()

        if info_entreprise:
            raison, type_e, matricule, adresse = info_entreprise
            entreprise = Entreprise.objects.filter(matricule_fiscal=matricule).first()
            ancien_gerant = entreprise.gerant if entreprise else None
            entreprise = entreprise or Entreprise(matricule_fiscal=matricule)
            entreprise.rasion_social = raison
            entreprise.type_entreprise = type_e
            entreprise.adresse = adresse
            entreprise.gerant = user
            entreprise.full_clean()
            entreprise.save()
            # l'ancien gerant fictif (sans mot de passe utilisable) n'a plus d'entreprise
            if ancien_gerant and ancien_gerant != user and not ancien_gerant.has_usable_password():
                ancien_gerant.delete()
        print(f'{username:15} role={role:6} entreprise={user.entreprise if info_entreprise else "-"}')


if __name__ == '__main__':
    main()
