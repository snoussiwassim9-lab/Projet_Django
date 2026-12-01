#!/usr/bin/env bash
# Workshop Securite - Etape A1 : constat, l'API est ouverte.
# usage (Git Bash, serveur lance, depuis la racine) : bash scripts/securite_a1_constat.sh
# Toutes les requetes sont ANONYMES (aucun -u, aucun header Authorization).
# ATTENTION : ce script supprime reellement des donnees -> sauvegardez la base avant.
API=http://127.0.0.1:8000/api
J='-H Content-Type:application/json'
show() {
  label=$1; shift
  code=$(curl -s -o api_body.txt -w '%{http_code}' "$@")
  printf '%-62s -> %s  %s\n' "$label" "$code" "$(head -c 150 api_body.txt | tr -d '\n')"
}
jid() { python -c "import json;print(json.load(open('api_body.txt')).get('id',''))" 2>/dev/null; }

show "GET  /api/expeditions/ (lecture de toutes les donnees)" $API/expeditions/
show "POST expedition test, entreprise=1" -X POST $J -d '{"ville_depart":"Sousse","ville_arrive":"Tunis","poids_kg":"100.00","date_souhaitee":"2027-01-25","description":"Expedition de test","entreprise":1}' $API/expeditions/
ID=$(jid)
show "DELETE /api/expeditions/$ID/ (l'expedition de test)" -X DELETE $API/expeditions/$ID/
show "POST au nom de Carthage Ceramique (entreprise=5, chargeur_a)" -X POST $J -d '{"ville_depart":"Gabes","ville_arrive":"Sfax","poids_kg":"500","date_souhaitee":"2027-02-01","description":"Fausse expedition","entreprise":5}' $API/expeditions/
show "PATCH /api/expeditions/1/ statut=annulle (expedition reelle)" -X PATCH $J -d '{"statut":"a"}' $API/expeditions/1/
show "DELETE /api/expeditions/2/ (expedition reelle d'un chargeur)" -X DELETE $API/expeditions/2/
show "POST vehicule au nom de Cap Bon Logistique (entreprise=6)" -X POST $J -d '{"immatriculation":"777TU7777","type_vehicule":"A","capacite_kg":5000,"entreprise":6}' $API/vehicules/
show "DELETE /api/vehicules/5/ (vehicule de Sahel Transport)" -X DELETE $API/vehicules/5/
rm -f api_body.txt
