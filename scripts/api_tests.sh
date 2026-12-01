#!/usr/bin/env bash
# usage (Git Bash, serveur lance) : bash scripts/api_tests.sh  -> rejoue les tableaux A2 / A2.1 avec curl
# Depuis le workshop Securite, l'API exige une authentification : on appelle
# l'API en tant que chargeur_a (mot de passe lu dans .env, jamais affiche).
set -a; . ./.env; set +a
AUTH=(-u "chargeur_a:$TEST_PASSWORD_CHARGEUR_A")
B=http://127.0.0.1:8000/api/expeditions
J='-H Content-Type:application/json'
VALID='{"ville_depart":"Sfax","ville_arrive":"Tunis","poids_kg":"850.00","date_souhaitee":"2027-03-20","description":"Palettes de carreaux de ceramique","entreprise":1,"statut":"e"}'
show() { # $1 label, then curl args
  label=$1; shift
  out=$(curl -s -o api_body.txt -w '%{http_code}' "${AUTH[@]}" "$@")
  body=$(head -c 400 api_body.txt | tr -d '\n')
  if [[ $body == *"<title>"* ]]; then body=$(grep -o '<title>[^<]*' api_body.txt | head -1 | sed 's/<title>//; s/^ *//'); fi
  printf '%-44s -> %s  %s\n' "$label" "$out" "${body:0:230}"
}
jid() { python -c "import json;print(json.load(open('api_body.txt')).get('id',''))" 2>/dev/null; }
with() { python -c "import json,sys;d=json.loads(sys.argv[1]);d.update(json.loads(sys.argv[2]));print(json.dumps(d))" "$VALID" "$1"; }

echo "===== Tableau A2 (CRUD) ====="
show "1  GET /api/expeditions/"  $B/ ; echo "   (nb elements: $(python -c "import json;print(len(json.load(open('api_body.txt'))) if isinstance(json.load(open('api_body.txt')),list) else json.load(open('api_body.txt'))['count'])"))"
show "2  POST valide" -X POST $J -d "$VALID" $B/ ; ID=$(jid)
show "3  POST poids_kg=-5" -X POST $J -d "$(with '{"poids_kg":"-5"}')" $B/
show "4  GET /api/expeditions/$ID/" $B/$ID/
show "5  GET /api/expeditions/9999/" $B/9999/
show "6  PUT complet" -X PUT $J -d "$(with '{"ville_arrive":"Sousse","poids_kg":"900.5"}')" $B/$ID/
show "7  PUT incomplet" -X PUT $J -d '{"description":"seulement la description"}' $B/$ID/
show "8  PATCH description" -X PATCH $J -d '{"description":"Modifiee par PATCH"}' $B/$ID/
show "9  DELETE /api/expeditions/$ID/" -X DELETE $B/$ID/
show "10 DELETE (2e fois)" -X DELETE $B/$ID/

echo "===== Tableau A2.1 (regles de validation, POST) ====="
for case in '1 Jeu valide|{}' '2 poids_kg=-5|{"poids_kg":"-5"}' '3 poids_kg=0|{"poids_kg":"0"}' \
            '4 entreprise=2 (ignore : read-only)|{"entreprise":2}' '5 ville_arrive=ville_depart|{"ville_arrive":" sfax "}' \
            '6 date_souhaitee passee|{"date_souhaitee":"2020-01-01"}'; do
  show "${case%%|*}" -X POST $J -d "$(with "${case#*|}")" $B/
  id=$(jid); [ -n "$id" ] && curl -s -o /dev/null "${AUTH[@]}" -X DELETE $B/$id/ && echo "   (nettoyage : DELETE $id)"
done
echo "===== Router ====="
show "GET /api/ (racine DefaultRouter)" http://127.0.0.1:8000/api/
show "OPTIONS /api/expeditions/" -X OPTIONS http://127.0.0.1:8000/api/expeditions/
show "GET /api/expeditions/ (Browsable API, HTML)" -H "Accept: text/html" http://127.0.0.1:8000/api/expeditions/
