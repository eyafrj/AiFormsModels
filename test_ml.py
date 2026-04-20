import requests
import json

# Test data
test_data = {
    "anciennete_mois": 24,
    "type_contrat": "CDI",
    "solde_conges": 15,
    "performance": 4,
    "action": "demission"
}

# Call Flask API
response = requests.post("http://localhost:5000/predict", json=test_data)

if response.status_code == 200:
    result = response.json()
    print("✅ Réponse de Flask:")
    print(json.dumps(result, indent=2))
else:
    print(f"❌ Erreur: {response.status_code}")
    print(response.text)