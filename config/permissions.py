"""Permissions de l'API TransConnect (matrice des droits du workshop Securite).

Les roles du modele Utilisateur sont stockes sous forme de codes :
'c' = chargeur, 't' = transporteur, 'admin' = administrateur.
Attention : IsAdminUser de DRF teste is_staff, pas notre champ role.
"""
from rest_framework import permissions

ROLE_CHARGEUR = 'c'
ROLE_TRANSPORTEUR = 't'
ROLE_ADMIN = 'admin'


def _a_le_role(user, role):
    return bool(user and user.is_authenticated and getattr(user, 'role', None) == role)


def entreprise_de(user):
    """Entreprise geree par l'utilisateur, ou None (un admin n'en a pas forcement).

    user.entreprise est la relation inverse du OneToOneField Entreprise.gerant
    (related_name='entreprise') ; elle leve une exception s'il n'y en a pas.
    """
    return getattr(user, 'entreprise', None)


class IsChargeur(permissions.BasePermission):
    """Autorise uniquement les utilisateurs dont le role est chargeur."""
    message = "Reserve aux chargeurs."

    def has_permission(self, request, view):
        return _a_le_role(request.user, ROLE_CHARGEUR)


class IsOwnerEntrepriseOrAdmin(permissions.BasePermission):
    """Acces a un objet reserve a l'entreprise proprietaire (ou a un admin).

    Le champ proprietaire vaut 'entreprise' par defaut ; une vue peut le changer
    avec un attribut owner_field (ex. 'transporteur' pour Offre).
    """
    message = "Vous n'etes pas proprietaire de cette ressource."

    def has_object_permission(self, request, view, obj):
        user = request.user
        # on teste le role AVANT d'acceder a user.entreprise (un admin n'en a pas)
        if _a_le_role(user, ROLE_ADMIN):
            return True
        entreprise = entreprise_de(user)
        if entreprise is None:
            return False
        owner_field = getattr(view, 'owner_field', 'entreprise')
        return getattr(obj, f'{owner_field}_id') == entreprise.pk
