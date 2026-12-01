#!/usr/bin/env bash
# Workshop Securite - Etape A5 : matrice de tests 401 / 403 sur /api/expeditions/
# usage (Git Bash, serveur lance, depuis la racine) : bash scripts/securite_a5_matrice.sh
# Les mots de passe sont lus dans .env (jamais affiches). chargeur_a utilise un
# Token DRF, les autres comptes l'authentification Basic.
set -a; . ./.env; set +a
API=http://127.0.0.1:8000/api
J='-H Content-Type:application/json'
basic() { u=$1; shift; v="TEST_PASSWORD_$(echo "$u" | tr a-z A-Z)"; curl -s -o api_body.txt -w '%{http_code}' -u "$u:${!v}" "$@"; }
token_a() { curl -s -o api_body.txt -w '%{http_code}' -H "Authorization: Token $TOKEN_A" "$@"; }
jget() { python -c "import json;print(json.load(open('api_body.txt')).get('$1',''))" 2>/dev/null; }
body() { head -c 110 api_body.txt | tr -d '\n'; }
exp() { echo "{\"ville_depart\":\"$1\",\"ville_arrive\":\"$2\",\"poids_kg\":\"250\",\"date_souhaitee\":\"2027-03-15\",\"description\":\"test securite\"$3}"; }
row() { printf '%-3s %-15s %-48s attendu %-4s -> observe %s  %s\n' "$1" "$2" "$3" "$4" "$5" "$6"; }

# --- preparation : token de chargeur_a + une expedition de test de chargeur_b
TOKEN_A=$(curl -s -X POST $J -d "{\"username\":\"chargeur_a\",\"password\":\"$TEST_PASSWORD_CHARGEUR_A\"}" $API/auth/token/ \
          | python -c "import json,sys;print(json.load(sys.stdin)['token'])")
basic chargeur_b -X POST $J -d "$(exp Sousse Bizerte)" $API/expeditions/ >/dev/null; B=$(jget id)
echo "(preparation : token chargeur_a obtenu ; expedition de test de chargeur_b = $B)"

c=$(curl -s -o api_body.txt -w '%{http_code}' $API/expeditions/);                     row 1 Anonyme "GET /api/expeditions/" 401 "$c" "$(body)"
c=$(curl -s -o api_body.txt -w '%{http_code}' -H 'Authorization: Token abc' $API/expeditions/); row 2 "Token invalide" "GET avec Authorization: Token abc" 401 "$c" "$(body)"
c=$(token_a $API/expeditions/);                                                        row 3 chargeur_a "GET /api/expeditions/" 200 "$c"
c=$(basic transporteur_a -X POST $J -d "$(exp Sfax Tunis)" $API/expeditions/);         row 4 transporteur_a "POST /api/expeditions/" 403 "$c" "$(body)"
c=$(token_a -X POST $J -d "$(exp Gabes Sfax ',"entreprise":3')" $API/expeditions/);   A=$(jget id)
                                                    row 5 chargeur_a "POST valide (avec \"entreprise\":3 ignore)" "201" "$c" "entreprise=$(jget entreprise) (5 = A)"
c=$(token_a -X PATCH $J -d '{"description":"modif"}' $API/expeditions/$B/);           row 6 chargeur_a "PATCH expedition $B de chargeur_b" 403 "$c" "$(body)"
c=$(token_a -X PATCH $J -d '{"description":"modif"}' $API/expeditions/$A/);           row 7 chargeur_a "PATCH de sa propre expedition $A" 200 "$c"
c=$(token_a -X DELETE $API/expeditions/$A/);                                          row 8 chargeur_a "DELETE de sa propre expedition $A" 204 "$c"
c=$(basic transporteur_a -X DELETE $API/expeditions/$B/);                             row 10 transporteur_a "DELETE expedition $B (de chargeur_b)" 403 "$c" "$(body)"
c=$(basic admin_a -X DELETE $API/expeditions/$B/);                                    row 9 admin_a "DELETE expedition de test $B de chargeur_b" 204 "$c"
rm -f api_body.txt
