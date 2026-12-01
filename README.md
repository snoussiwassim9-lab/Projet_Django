# TransConnect

Plateforme Django de mise en relation entre entreprises **chargeurs** et **transporteurs** tunisiennes.

## Lancer le projet

```bash
uv sync
uv run python manage.py migrate
uv run python manage.py runserver
```

- Site web (Jalon 1) : http://127.0.0.1:8000/
- Admin : http://127.0.0.1:8000/admin/
- API REST (Jalon 2) : http://127.0.0.1:8000/api/

---

## API REST

L'API est construite avec Django REST Framework. Elle est **volontairement ouverte** (aucune authentification) : sa sécurisation fait l'objet du workshop suivant.
Le code de l'API est séparé des vues MVT : `serializers.py` et `api_views.py` dans chaque application, et les routes sont déclarées dans `config/urls.py` via un `DefaultRouter`.

| Méthode | Endpoint | Action | Codes |
|---|---|---|---|
| GET | `/api/` | Racine de l'API (liste des ressources) | 200 |
| GET | `/api/expeditions/` | Liste des expéditions | 200 |
| POST | `/api/expeditions/` | Créer une expédition (`reference` générée par le serveur) | 201 / 400 |
| GET | `/api/expeditions/{id}/` | Détail | 200 / 404 |
| PUT | `/api/expeditions/{id}/` | Remplacement complet | 200 / 400 / 404 |
| PATCH | `/api/expeditions/{id}/` | Modification partielle | 200 / 400 / 404 |
| DELETE | `/api/expeditions/{id}/` | Suppression (pas de corps dans la réponse) | 204 / 404 |

Champs en lecture seule : `id`, `reference`, `created_at`, `updated_at`.

Exemple de requête (Git Bash) :

```bash
curl -i -X POST http://127.0.0.1:8000/api/expeditions/ \
  -H "Content-Type: application/json" \
  -d '{"ville_depart": "Sfax", "ville_arrive": "Tunis", "poids_kg": "850.00",
       "date_souhaitee": "2027-03-20", "description": "Palettes de carreaux de ceramique",
       "entreprise": 1}'
```

> Le champ s'appelle `ville_arrive` dans notre modèle (et non `ville_arrivee` comme dans l'énoncé). Nous ne l'avons pas renommé, car l'API doit s'appuyer sur le modèle existant.

Les ressources `vehicules`, `offres` (avec `/api/expeditions/{id}/offres/`) et `entreprises` (lecture seule) seront exposées dans la suite du workshop. Leurs fichiers `serializers.py` et `api_views.py` sont déjà créés.

Le script `scripts/api_tests.sh` rejoue tous les tests ci-dessous avec `curl`, une fois le serveur lancé.

---

## Workshop DRF — Partie A

### Jeu de données

| Rôle | pk | Entreprise |
|---|---|---|
| Chargeur | 1 | TransConnect Logistique |
| Chargeur | 3 | Medjerda Agro |
| Transporteur | 2 | Rapid Transport SARL |
| Transporteur | 4 | Sahel Transport |

La base contient aussi 5 véhicules, 6 expéditions (Tunis, Sfax, Sousse, Bizerte, Gabès, Nabeul, Monastir…) et 4 offres.

**Correction préalable (`Fix:`) :** `poids_kg` était déclaré avec `max_digits=4, decimal_places=3`, donc 9,999 kg au maximum. Une expédition valide de 850 kg était donc refusée. Nous l'avons passé à `max_digits=10` (migration `0006`).

### A1.1 — Inventaire : où vit chaque règle ?

État **initial** du modèle `Expedition` :

| Règle | validators=[…] | clean() | save() | constraints | Absente |
|---|:-:|:-:|:-:|:-:|:-:|
| Poids strictement positif | ☑ *(partiel : `MinValueValidator(0)` accepte 0)* | ☐ | ☐ | ☐ | ☐ |
| Entreprise de type chargeur | ☐ | ☑ | ☑ *(indirect : `save()` appelle `full_clean()`)* | ☐ | ☐ |
| Villes de départ et d'arrivée différentes | ☐ | ☐ | ☐ | ☐ | ☑ |
| Date souhaitée non passée | ☐ | ☐ | ☐ | ☐ | ☑ |

Preuve dans le shell : `full_clean()` avec un transporteur (pk 2), `Sfax → Sfax` et une date en 2020.

```text
poids -5 -> {'poids_kg': ['Ensure this value is greater than or equal to 0.'],
             'entreprise': ['Une expedition ne peut etre creee que par un chargeur']}
poids 0  -> {'entreprise': ['Une expedition ne peut etre creee que par un chargeur']}
```

Le modèle n'applique donc que deux règles : poids ≥ 0 et entreprise chargeur. Il laisse passer un poids nul, des villes identiques et une date passée.

### A2 — Tests CRUD (APIView)

Ces codes ont été observés avec `curl`. Ils sont **identiques** après le refactoring en `ModelViewSet` + router (étape A3).

| # | Requête | Attendu | Observé (APIView) | Observé (ViewSet) |
|---|---|---|---|---|
| 1 | `GET /api/expeditions/` | 200 + liste JSON | **200** (6 éléments) | **200** |
| 2 | POST avec un jeu de données valide | 201 + `reference` générée | **201** (`EXP_2600007`) | **201** |
| 3 | POST avec un poids négatif | 400 + message | **400** | **400** |
| 4 | `GET /api/expeditions/{id}/` | 200 | **200** | **200** |
| 5 | `GET /api/expeditions/9999/` | 404 | **404** | **404** |
| 6 | PUT avec toutes les données | 200 | **200** | **200** |
| 7 | PUT avec un payload incomplet | 400 | **400** (5 champs « required ») | **400** |
| 8 | `PATCH {"description": "..."}` | 200, seul ce champ change | **200** | **200** |
| 9 | `DELETE /api/expeditions/{id}/` | 204 sans corps | **204** | **204** |
| 10 | DELETE du même id une seconde fois | 404 | **404** | **404** |

Avec le `DefaultRouter`, `GET /api/` renvoie 200 (`{"expeditions": ".../api/expeditions/"}`), `OPTIONS /api/expeditions/` renvoie 200 (métadonnées) et la Browsable API s'affiche en HTML.

### A2.1 — L'API applique-t-elle les règles ? (POST)

| # | Requête POST | Observé **avant** correction | Explication | Observé **après** correction (A2.4) |
|---|---|---|---|---|
| 1 | Jeu de données valide | **201** | — | **201** |
| 2 | `poids_kg = -5` | **400** `Ensure this value is greater than or equal to 0.` | Le validateur du champ est repris par DRF | **400** `Le poids doit etre strictement positif.` |
| 3 | `poids_kg = 0` | **201** ⚠ enregistré | `MinValueValidator(0)` accepte 0 | **400** `Le poids doit etre strictement positif.` |
| 4 | Entreprise de type transporteur | **500** ⚠ `ValidationError` | La règle est dans `clean()`, que DRF n'appelle pas ; `save()` appelle `full_clean()` et lève une exception non gérée | **400** `Une expedition ne peut etre creee que par un chargeur` |
| 5 | `ville_arrive = ville_depart` (`" sfax "`) | **201** ⚠ enregistré | Règle absente | **400** `La ville d'arrivee doit etre differente de la ville de depart.` |
| 6 | `date_souhaitee` dans le passé | **201** ⚠ enregistré | Règle absente | **400** `La date souhaitee ne peut pas etre dans le passe.` |

Les expéditions incohérentes créées avec un 201 ont été supprimées aussitôt (DELETE).

Les règles sont aussi vérifiées en **PATCH**, car la valeur d'un champ absent est reprise de l'instance :

- `PATCH {"ville_arrive": " TUNIS "}` sur une expédition `Tunis → Sfax` renvoie 400.
- `PATCH {"entreprise": 2}` renvoie 400.
- L'objet réel n'est pas modifié tant que la validation n'a pas réussi, parce que `validate()` travaille sur une copie.

### A2.3 — Corrections appliquées (chaque règle écrite une seule fois)

| Règle | Où elle vit maintenant | Comment l'API l'utilise |
|---|---|---|
| Poids > 0 | Modèle : `MinValueValidator(Decimal('0.001'), message=…)` (migration `0007`) | Reprise automatiquement par DRF (et par l'admin et les formulaires) |
| Entreprise chargeur | Modèle : `Expedition.clean()` | `ExpeditionSerializer.validate()` appelle `clean()` sur une copie de l'instance et convertit la `ValidationError` Django en erreur DRF, donc en 400 |
| Villes différentes | Serializer : `validate()` (casse et espaces ignorés) | Règle de saisie propre à l'API |
| Date non passée | Serializer : `validate_date_souhaitee()` | Règle de saisie propre à l'API : une ancienne expédition reste modifiable depuis l'admin |

**Piège rencontré :** DRF transforme le `MinValueValidator` d'un `DecimalField` en son propre contrôle `min_value` et **perd le message personnalisé** du modèle. Pour ne pas recopier le texte, le serializer relit ce message directement sur le champ du modèle (`extra_kwargs → error_messages['min_value']`).

### A4 — Bilan comparatif

**1. Combien de classes et de méthodes avec APIView, puis avec ModelViewSet ? Qu'a-t-on gagné ?**
Avec `APIView`, nous avons écrit **2 classes** (`ExpeditionList`, `ExpeditionDetail`) et **7 méthodes** (`get` et `post` pour la liste ; `get_object`, `get`, `put`, `patch` et `delete` pour le détail), plus **2 routes** déclarées à la main.
Avec `ModelViewSet`, il suffit d'**1 classe**, de **0 méthode** et de **2 attributs** (`queryset`, `serializer_class`). Les routes sont générées par le router.
On gagne moins de code répétitif (validation, codes 201/204/400/404), des URLs générées automatiquement, la page racine `/api/` et un comportement standard et cohérent. Les codes HTTP observés sont strictement les mêmes.

**2. Quand utiliser encore une APIView ou un `@api_view` ?**
Quand l'endpoint ne correspond pas à un CRUD sur un modèle :
- une action métier (« accepter une offre », « publier une expédition ») ;
- un calcul ou une statistique (nombre d'expéditions par ville, prix moyen) ;
- un endpoint qui combine plusieurs modèles ;
- l'appel à un service externe ;
- quand on veut un contrôle total de chaque verbe et de chaque code de statut.

**3. Pourquoi un PUT incomplet renvoie 400 alors qu'un PATCH identique renvoie 200 ?**
PUT signifie *remplacement complet* de la ressource. Le serializer est créé sans `partial`, donc tous les champs obligatoires (`ville_depart`, `ville_arrive`, `poids_kg`, `date_souhaitee`, `entreprise`) doivent être fournis, sinon il renvoie « This field is required. ».
PATCH est une *modification partielle* (`partial=True`) : seuls les champs envoyés sont validés et modifiés, les autres gardent leur valeur.

**4. Où vit chaque règle et pourquoi ? Pourquoi l'admin applique `clean()` mais pas DRF ?**
Le détail est dans le tableau A2.3. En résumé :
- le **poids** est une règle sur un seul champ, elle est dans le modèle ;
- la règle **entreprise chargeur** est une règle métier sur une relation, elle reste dans `clean()` du modèle et le serializer la réutilise ;
- les règles **villes différentes** et **date non passée** n'ont de sens que pour la saisie via l'API, elles sont dans le serializer.

L'admin utilise un `ModelForm`, dont la validation (`_post_clean()`) appelle `instance.full_clean()` : les validateurs, `clean()` et l'unicité sont donc vérifiés.
DRF remplace le formulaire par le serializer. Celui-ci ne reprend que ce qui est déclaré sur les champs (validators, max_length, choices, unique…) et n'appelle jamais `full_clean()` ni `clean()`. Il faut donc les appeler explicitement dans `validate()`.

**5. Pourquoi une exception dans `save()` donne 500, alors qu'une `ValidationError` du serializer donne 400 ?**
`serializers.ValidationError` est levée pendant `is_valid()`. DRF l'intercepte et la transforme en réponse **400** avec le détail des erreurs, car la requête du client est invalide.
`save()` est appelé *après* une validation réussie. Une `django.core.exceptions.ValidationError` (ou une `IntegrityError` levée par une contrainte) qui sort de `save()` n'est pas une exception DRF. Le gestionnaire d'exceptions de DRF ne la connaît pas, elle remonte jusqu'à Django et devient une erreur serveur **500**, car c'est le serveur qui a échoué.

**6. Le champ `entreprise` est fourni par le client lors du POST : quel problème ?**
N'importe quel client peut créer, modifier ou réassigner une expédition **au nom de n'importe quelle entreprise** chargeur. Il lui suffit d'envoyer son pk : c'est de l'usurpation d'identité, et un chargeur peut polluer ou détourner les données d'un concurrent.
L'entreprise devrait être déduite de l'utilisateur authentifié (`request.user.entreprise`), c'est-à-dire déclarée `read_only` dans le serializer et renseignée dans `perform_create()`. Les permissions doivent aussi empêcher de modifier les expéditions d'une autre entreprise. C'est l'objet du workshop de sécurisation (AA6).
