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

L'API est construite avec Django REST Framework. Depuis le workshop Sécurité, **toute l'API exige un utilisateur authentifié** (voir « Workshop Sécurité — Partie A »).

Trois méthodes d'authentification sont acceptées :

| Méthode | Comment l'utiliser |
|---|---|
| Token DRF | `POST /api/auth/token/` avec `{"username": "...", "password": "..."}`, qui renvoie `{"token": "..."}`. Ensuite, envoyer l'en-tête `Authorization: Token <token>`. |
| Session | Lien **Log in** de la Browsable API (`/api-auth/login/`) |
| Basic | `curl -u <username>:<mot_de_passe> ...` (à n'utiliser qu'en HTTPS) |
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
| GET | `/api/vehicules/` | Liste des véhicules | 200 |
| POST | `/api/vehicules/` | Créer un véhicule (immatriculation normalisée par le serveur) | 201 / 400 |
| GET | `/api/vehicules/{id}/` | Détail | 200 / 404 |
| PUT | `/api/vehicules/{id}/` | Remplacement complet | 200 / 400 / 404 |
| PATCH | `/api/vehicules/{id}/` | Modification partielle | 200 / 400 / 404 |
| DELETE | `/api/vehicules/{id}/` | Suppression (supprime aussi les offres qui utilisent ce véhicule) | 204 / 404 |

Champs en lecture seule : `id`, `reference` (expéditions), `created_at`, `updated_at`.

Exemple de requête (Git Bash) :

```bash
curl -i -X POST http://127.0.0.1:8000/api/expeditions/ \
  -H "Content-Type: application/json" \
  -d '{"ville_depart": "Sfax", "ville_arrive": "Tunis", "poids_kg": "850.00",
       "date_souhaitee": "2027-03-20", "description": "Palettes de carreaux de ceramique",
       "entreprise": 1}'
```

> Le champ s'appelle `ville_arrive` dans notre modèle (et non `ville_arrivee` comme dans l'énoncé). Nous ne l'avons pas renommé, car l'API doit s'appuyer sur le modèle existant.

Les ressources `offres` (avec `/api/expeditions/{id}/offres/`) et `entreprises` (lecture seule) seront exposées dans la suite du workshop. Leurs fichiers `serializers.py` et `api_views.py` sont déjà créés.

Une fois le serveur lancé, `scripts/api_tests.sh` (expéditions) et `scripts/api_tests_vehicules.sh` (véhicules) rejouent tous les tests ci-dessous avec `curl`. Depuis le workshop Sécurité, ils s'authentifient en tant que `chargeur_a` et `transporteur_a`, avec les mots de passe lus dans `.env`.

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

---

## Workshop DRF — Ressource Vehicule

Nous avons suivi la même démarche que pour Expedition :

1. le serializer sans validation ;
2. la version `APIView`, testée **avant** toute correction ;
3. la correction des règles, chacune écrite une seule fois ;
4. le refactoring en `ModelViewSet`, enregistré dans le même `DefaultRouter`.

### Inventaire : où vit chaque règle ?

État **initial** du modèle `Vehicule` :

| Règle | validators=[…] | clean() | save() | unique / choices | Absente |
|---|:-:|:-:|:-:|:-:|:-:|
| Capacité strictement positive | ☑ `MinValueValidator(1)` | ☐ | ☐ | ☐ | ☐ |
| Type de véhicule parmi A / B | ☐ | ☐ | ☐ | ☑ `choices` | ☐ |
| Immatriculation unique (valeur exacte) | ☐ | ☐ | ☐ | ☑ `unique=True` | ☐ |
| L'entreprise est de type **transporteur** | ☐ | ☐ | ☐ | ☐ | ☑ *(seulement un filtre de liste déroulante dans le formulaire web)* |
| Même plaque écrite avec une autre casse ou d'autres espaces (`123 tu 4567` = `123TU4567`) | ☐ | ☐ | ☐ | ☐ | ☑ |

Preuve dans le shell : `Vehicule(immatriculation='123 tu 4567', capacite_kg=0, entreprise_id=1).full_clean()` ne signale que `capacite_kg`. Le modèle accepte donc un véhicule appartenant à un chargeur, ainsi qu'une plaque en double écrite autrement.

### Tests CRUD

Ces codes ont été observés avec `curl` (`scripts/api_tests_vehicules.sh`). Ils sont **identiques** avec `APIView` et avec `ModelViewSet` + router.

| # | Requête | Attendu | Observé (APIView) | Observé (ViewSet) |
|---|---|---|---|---|
| 1 | `GET /api/vehicules/` | 200 + liste JSON | **200** (5 éléments) | **200** |
| 2 | POST avec un jeu de données valide | 201 | **201** | **201** |
| 3 | POST avec `capacite_kg = 0` | 400 | **400** | **400** |
| 4 | `GET /api/vehicules/{id}/` | 200 | **200** | **200** |
| 5 | `GET /api/vehicules/9999/` | 404 | **404** | **404** |
| 6 | PUT avec toutes les données | 200 | **200** | **200** |
| 7 | PUT incomplet (`{"Disponible": false}`) | 400 | **400** (3 champs « required ») | **400** |
| 8 | `PATCH {"Disponible": false}` | 200 | **200** | **200** |
| 9 | `DELETE /api/vehicules/{id}/` | 204 sans corps | **204** | **204** |
| 10 | DELETE du même id une seconde fois | 404 | **404** | **404** |

### L'API applique-t-elle les règles ?

| # | Requête | Observé **avant** correction | Explication | Observé **après** correction |
|---|---|---|---|---|
| 1 | POST jeu de données valide | **201** | — | **201** |
| 2 | POST `capacite_kg = 0` | **400** | Le validateur du champ est repris par DRF | **400** |
| 3 | POST `capacite_kg = -5` | **400** | Idem | **400** |
| 4 | POST `type_vehicule = "Z"` | **400** `"Z" is not a valid choice.` | `choices` est repris par DRF | **400** |
| 5 | POST avec une entreprise **chargeur** (pk 1) | **201** ⚠ enregistré | Règle absente du modèle | **400** `Un vehicule ne peut appartenir qu'a une entreprise transporteur.` |
| 6 | POST `immatriculation = "123TU4567"` (existante) | **400** `already exists` | `unique=True` est repris par DRF (`UniqueValidator`) | **400** |
| 7 | POST `immatriculation = " 123 tu 4567 "` | **201** ⚠ doublon enregistré | `unique` ne compare que la valeur exacte | **400** `Un vehicule immatricule 123TU4567 existe deja.` |
| 8 | `PATCH /api/vehicules/1/ {"entreprise": 1}` | **200** ⚠ véhicule donné à un chargeur | Règle absente | **400** |
| 9 | `PATCH /api/vehicules/1/ {"immatriculation": " 234 tu 5678 "}` | **200** ⚠ doublon de `234TU5678` | Idem | **400** |
| 10 | `PATCH /api/vehicules/1/ {"immatriculation": "123 tu 4567"}` (sa propre plaque) | **200** (enregistrée `123 tu 4567`) | — | **200**, enregistrée sous la forme normalisée `123TU4567` |

Les véhicules incohérents créés avec un 201 ont été supprimés aussitôt (DELETE).

### Corrections appliquées (chaque règle écrite une seule fois)

| Règle | Où elle vit maintenant | Pourquoi |
|---|---|---|
| Capacité > 0, type A / B, plaque unique | Modèle (`validators`, `choices`, `unique`), inchangé | Déjà repris automatiquement par DRF, l'admin et les formulaires |
| Entreprise transporteur | Modèle : `Vehicule.clean()` (nouveau, sans migration). `VehiculeSerializer.validate()` l'appelle sur une **copie** de l'instance et convertit l'erreur en 400 | C'est une règle **métier** sur une relation. Placée dans le modèle, elle protège aussi l'admin et le formulaire web, qui appellent `full_clean()` |
| Plaque sans doublon, casse et espaces ignorés | Serializer : `validate_immatriculation()` normalise la plaque (`" 123 tu 4567 "` → `"123TU4567"`) et cherche un doublon sur la forme normalisée de toutes les plaques (`Upper(Replace(...))`), en excluant le véhicule modifié | C'est une règle de **saisie** propre à l'API. Elle s'exécute après `UniqueValidator`, qui ne voit que la valeur brute ; c'est pourquoi elle refait la vérification sur la forme normalisée |

Comme pour Expedition, la validation ne passe pas par `save()`. Une règle cachée dans `save()` donnerait un 500 au lieu d'un 400 lisible.

---

## Workshop Sécurité — Partie A

### Comptes de test

Ces comptes sont créés par `uv run python scripts/create_test_accounts.py`. Leurs mots de passe sont générés aléatoirement et stockés **uniquement** dans le fichier local `.env`, qui est ignoré par git. Ils ne figurent jamais dans le dépôt.

| Compte | Rôle (`role`) | Entreprise liée |
|---|---|---|
| `chargeur_a` | chargeur (`c`) | Carthage Ceramique SARL (pk 5) |
| `chargeur_b` | chargeur (`c`) | Medjerda Agro (pk 3) |
| `transporteur_a` | transporteur (`t`) | Cap Bon Logistique (pk 6) |
| `transporteur_b` | transporteur (`t`) | Sahel Transport (pk 4) |
| `admin_a` | administrateur (`admin`) | — |

> Dans notre modèle `Utilisateur`, les rôles sont stockés sous les codes `c`, `t` et `admin`, et non `chargeur`, `transporteur` et `administrateur` comme dans l'énoncé. Les permissions comparent donc ces codes.

### A1 — Constat : l'API est ouverte

Toutes les requêtes ci-dessous sont **anonymes** : pas de `-u`, pas d'en-tête `Authorization`. Le script `scripts/securite_a1_constat.sh` permet de les rejouer, après avoir sauvegardé la base. Voici les résultats observés :

| Requête anonyme | Observé |
|---|---|
| `GET /api/expeditions/` | **200** : toutes les expéditions sont lisibles |
| `POST /api/expeditions/` (expédition de test, `entreprise: 1`) | **201** : créée |
| `DELETE /api/expeditions/{id_de_test}/` | **204** : supprimée |
| `POST /api/expeditions/` avec `"entreprise": 5` (Carthage Ceramique, entreprise de `chargeur_a`) | **201** : publiée au nom de cette entreprise |
| `PATCH /api/expeditions/1/ {"statut": "a"}` (expédition réelle) | **200** : annulée |
| `DELETE /api/expeditions/2/` (expédition réelle d'un chargeur) | **204** : supprimée |
| `POST /api/vehicules/` avec `"entreprise": 6` (Cap Bon Logistique) | **201** : véhicule ajouté à la flotte d'une autre entreprise |
| `DELETE /api/vehicules/5/` (véhicule de Sahel Transport) | **204** : supprimé |

**Trois failles observées :**

1. **Aucune authentification.** N'importe qui, sans compte, peut lire, créer, modifier et supprimer toutes les ressources de l'API. L'API ne sait pas *qui* l'appelle, donc elle ne peut ni tracer ni bloquer quoi que ce soit.
2. **Aucune autorisation (ni par rôle, ni par propriétaire).** Rien ne vérifie *ce que* l'appelant a le droit de faire. Un client peut supprimer ou modifier les expéditions et les véhicules des autres entreprises (`DELETE /api/expeditions/2/` → 204). Rien n'empêche non plus un transporteur de créer une expédition, ou un chargeur de créer un véhicule : le rôle n'est jamais contrôlé.
3. **C'est le client qui choisit le champ `entreprise`.** Le propriétaire de la ressource est lu dans le corps de la requête au lieu d'être déduit de l'utilisateur authentifié. N'importe qui peut donc publier une expédition, ou enregistrer un véhicule, **au nom d'une autre entreprise** (usurpation d'identité). Même une fois l'authentification ajoutée, un chargeur connecté pourrait encore se faire passer pour un concurrent.

### A2 à A4 — Ce qui a été mis en place

- **Authentification** (`config/settings.py`) : `TokenAuthentication`, puis `SessionAuthentication`, puis `BasicAuthentication`. Les routes associées sont `api-auth/` (Browsable API) et `api/auth/token/`.
- **Permission par défaut** : `IsAuthenticated` sur toute l'API.
- **Permissions personnalisées** (`config/permissions.py`) :
  - `IsChargeur` vérifie le rôle de l'utilisateur.
  - `IsOwnerEntrepriseOrAdmin` vérifie l'objet : soit l'entreprise propriétaire est celle de l'utilisateur, soit l'utilisateur a le rôle `admin`. Le rôle est testé **avant** d'accéder à `user.entreprise`, car un admin n'a pas d'entreprise. Le champ propriétaire vaut `entreprise` par défaut et peut être changé par un attribut `owner_field` de la vue.
- **`ExpeditionViewSet.get_permissions()`** :

  | Action | Permissions |
  |---|---|
  | `create` | `IsAuthenticated`, `IsChargeur` |
  | `update`, `partial_update`, `destroy` | `IsAuthenticated`, `IsOwnerEntrepriseOrAdmin` |
  | lecture | `IsAuthenticated` |

- **Ne plus faire confiance au client** : `entreprise` est en lecture seule dans le serializer, et `perform_create` utilise l'entreprise de l'utilisateur authentifié. Un chargeur **sans entreprise** reçoit un 403 clair (et non un 500).

### A5 — Matrice de tests 401 / 403

Ces codes ont été observés avec `curl` (`scripts/securite_a5_matrice.sh`). `chargeur_a` s'authentifie par **Token**, les autres comptes par **Basic**. Le cas 10 est joué avant le cas 9, puisque le cas 9 supprime l'expédition de test.

| # | Compte | Requête | Attendu | Observé |
|---|---|---|---|---|
| 1 | Anonyme | `GET /api/expeditions/` | 401 | **401** `Authentication credentials were not provided.` + `WWW-Authenticate: Token` |
| 2 | Token invalide | `GET` avec `Authorization: Token abc` | 401 | **401** `Invalid token.` |
| 3 | `chargeur_a` | `GET /api/expeditions/` | 200 | **200** |
| 4 | `transporteur_a` | `POST /api/expeditions/` | 403 | **403** `Reserve aux chargeurs.` |
| 5 | `chargeur_a` | POST valide (avec `"entreprise": 3` dans le corps) | 201, entreprise = A | **201**, `entreprise = 5` (Carthage Ceramique = A) : la valeur envoyée est ignorée |
| 6 | `chargeur_a` | PATCH d'une expédition de `chargeur_b` | 403 | **403** `Vous n'etes pas proprietaire de cette ressource.` |
| 7 | `chargeur_a` | PATCH de sa propre expédition | 200 | **200** |
| 8 | `chargeur_a` | DELETE de sa propre expédition | 204 | **204** |
| 9 | `admin_a` | DELETE d'une expédition de test de `chargeur_b` | 204 | **204** |
| 10 | `transporteur_a` | DELETE de n'importe quelle expédition | 403 | **403** `Vous n'etes pas proprietaire de cette ressource.` |

**Non-régression (AA5) :** une fois authentifiés, `chargeur_a` (expéditions) et `transporteur_a` (véhicules) obtiennent exactement les mêmes codes CRUD et de validation qu'avant la sécurisation. Il y a une seule différence attendue : le POST avec `"entreprise": 2` renvoie maintenant 201 avec l'entreprise de l'utilisateur, car le champ est en lecture seule.

### Questions

**1. Pourquoi le cas 1 renvoie-t-il 401 alors que le cas 4 renvoie 403 ?**
Le cas 1 est un problème d'**authentification** : l'API ne sait pas qui appelle. **401 Unauthorized** signifie « identifiez-vous », et la réponse contient un en-tête `WWW-Authenticate` qui indique comment le faire.
Le cas 4 est un problème d'**autorisation** : `transporteur_a` est correctement identifié, mais son rôle ne lui donne pas le droit de créer une expédition. **403 Forbidden** signifie « je sais qui vous êtes, et c'est non » ; se réauthentifier n'y changerait rien.

**2. `SessionAuthentication` en premier : que constate-t-on ?**
Le cas 1 renvoie **403** `Authentication credentials were not provided.`, **sans** en-tête `WWW-Authenticate`, au lieu de 401.
DRF construit la réponse à un anonyme à partir du **premier** authentifieur de la liste. `SessionAuthentication` ne définit pas d'en-tête `WWW-Authenticate` (une session s'obtient par un formulaire, pas par un défi HTTP). Or un 401 doit obligatoirement porter cet en-tête : DRF renvoie donc un 403.
C'est trompeur pour un client mobile ou un ERP, qui ne sait plus s'il doit se (ré)authentifier. Avec `TokenAuthentication` en premier, on obtient un 401 et `WWW-Authenticate: Token`. L'ordre d'origine a été remis.

**3. Un chargeur peut encore modifier le statut de sa propre expédition via PATCH. Est-ce acceptable ?**
Non. Le statut représente l'avancement réel du transport (publiée, en cours, annulée, et plus tard « livrée »). Si le chargeur peut le changer librement, il peut sauter des étapes, revenir en arrière, ou déclarer « livrée » une expédition qu'aucun transporteur n'a prise en charge. Cela fausse le suivi et pourrait servir à refuser un paiement.

Il faudrait :
- rendre `statut` **en lecture seule** dans le serializer ;
- le faire évoluer par des **actions métier dédiées** (`@action` comme `publier`, `annuler`, `confirmer_livraison`), chacune avec sa propre permission (le chargeur publie ou annule ; le transporteur retenu déclare la livraison ; le chargeur confirme) ;
- mettre en place une **machine à états** qui n'autorise que les transitions valides (publiée → en cours → livrée, annulation seulement avant la prise en charge), et un historique des changements.

