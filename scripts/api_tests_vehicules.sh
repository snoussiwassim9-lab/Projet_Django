#!/usr/bin/env bash
# usage (Git Bash, serveur lance, depuis la racine du projet) : bash scripts/api_tests_vehicules.sh
# Rejoue les tableaux de tests de l'API Vehicule avec curl.
# Depuis le workshop Securite, l'API exige une authentification : on appelle
# l'API en tant que transporteur_a (mot de passe lu dans .env, jamais affiche).
set -a; . ./.env; set +a
AUTH=(-u "transporteur_a:$TEST_PASSWORD_TRANSPORTEUR_A")
B=http://127.0.0.1:8000/api/vehicules
J='-H Content-Type:application/json'
TRANSPORTEUR=2; CHARGEUR=1
VALID='{"immatriculation":"512TU3344","type_vehicule":"A","Disponible":true,"capacite_kg":8000,"entreprise":2}'
show() {
  label=$1; shift
  out=$(curl -s -o api_body.txt -w '%{http_code}' "${AUTH[@]}" "$@")
  body=$(head -c 400 api_body.txt | tr -d '\n')
  if [[ $body == *"<title>"* ]]; then body=$(grep -o '<title>[^<]*' api_body.txt | head -1 | sed 's/<title>//; s/^ *//'); fi
  printf '%-44s -> %s  %s\n' "$label" "$out" "${body:0:230}"
}
jid() { python -c "import json;print(json.load(open('api_body.txt')).get('id',''))" 2>/dev/null; }
with() { python -c "import json,sys;d=json.loads(sys.argv[1]);d.update(json.loads(sys.argv[2]));print(json.dumps(d))" "$VALID" "$1"; }

echo "===== Tableau CRUD Vehicule ====="
show "1  GET /api/vehicules/" $B/ ; echo "   (nb elements: $(python -c "import json;print(len(json.load(open('api_body.txt'))))"))"
show "2  POST valide" -X POST $J -d "$VALID" $B/ ; ID=$(jid)
show "3  POST capacite_kg=0" -X POST $J -d "$(with '{"capacite_kg":0,"immatriculation":"513TU3344"}')" $B/
show "4  GET /api/vehicules/$ID/" $B/$ID/
show "5  GET /api/vehicules/9999/" $B/9999/
show "6  PUT complet" -X PUT $J -d "$(with '{"type_vehicule":"B","capacite_kg":9500}')" $B/$ID/
show "7  PUT incomplet" -X PUT $J -d '{"Disponible":false}' $B/$ID/
show "8  PATCH Disponible=false" -X PATCH $J -d '{"Disponible":false}' $B/$ID/
show "9  DELETE /api/vehicules/$ID/" -X DELETE $B/$ID/
show "10 DELETE (2e fois)" -X DELETE $B/$ID/

echo "===== Tableau regles de validation (POST) ====="
for case in '1 Jeu valide|{}' '2 capacite_kg=0|{"capacite_kg":0}' '3 capacite_kg=-5|{"capacite_kg":-5}' \
            '4 type_vehicule=Z (hors choices)|{"type_vehicule":"Z"}' \
            '5 entreprise de type chargeur (pk 1)|{"entreprise":1}' \
            '6 immatriculation existante 123TU4567|{"immatriculation":"123TU4567"}' \
            '7 meme immat. autre casse/espaces|{"immatriculation":" 123 tu 4567 "}'; do
  show "${case%%|*}" -X POST $J -d "$(with "${case#*|}")" $B/
  id=$(jid); [ -n "$id" ] && curl -s -o /dev/null "${AUTH[@]}" -X DELETE $B/$id/ && echo "   (nettoyage : DELETE $id)"
done
echo "===== PATCH sur un vehicule existant (pk 1) ====="
show "PATCH entreprise=chargeur" -X PATCH $J -d '{"entreprise":1}' $B/1/
show "PATCH immatriculation=' 234 tu 5678 '" -X PATCH $J -d '{"immatriculation":" 234 tu 5678 "}' $B/1/
show "PATCH immatriculation='123 tu 4567' (lui-meme)" -X PATCH $J -d '{"immatriculation":"123 tu 4567"}' $B/1/
rm -f api_body.txt
