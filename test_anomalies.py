"""
Test anomalies et recommandations dynamiques
"""
from scoring_engine import detecter_anomalies, generer_recommandations, determiner_niveau_risque

print("=" * 60)
print("TEST 1 — Détection anomalies")
print("=" * 60)

# Cas 1 : contradiction satisfaction + risque départ
reponses_contradiction = [
    {'type': 'echelle', 'dimension': 'satisfaction',  'valeurEchelle': 5},
    {'type': 'echelle', 'dimension': 'satisfaction',  'valeurEchelle': 5},
    {'type': 'echelle', 'dimension': 'risque_depart', 'valeurEchelle': 5},
    {'type': 'echelle', 'dimension': 'risque_depart', 'valeurEchelle': 4},
]
print("\nCas 1 : satisfaction=5/5 + risque_depart=5/5")
anomalies = detecter_anomalies(reponses_contradiction)
for a in anomalies:
    print(f"  ⚠️ {a}")
if not anomalies:
    print("  ✅ Aucune anomalie")

# Cas 2 : burn-out
reponses_burnout = [
    {'type': 'echelle', 'dimension': 'engagement', 'valeurEchelle': 5},
    {'type': 'echelle', 'dimension': 'stress',     'valeurEchelle': 5},
    {'type': 'echelle', 'dimension': 'stress',     'valeurEchelle': 5},
]
print("\nCas 2 : engagement=5/5 + stress=5/5 (burn-out)")
anomalies = detecter_anomalies(reponses_burnout)
for a in anomalies:
    print(f"  ⚠️ {a}")

# Cas 3 : normal
reponses_normal = [
    {'type': 'echelle', 'dimension': 'engagement',  'valeurEchelle': 4},
    {'type': 'echelle', 'dimension': 'satisfaction', 'valeurEchelle': 4},
    {'type': 'echelle', 'dimension': 'stress',       'valeurEchelle': 2},
]
print("\nCas 3 : profil normal")
anomalies = detecter_anomalies(reponses_normal)
for a in anomalies:
    print(f"  ⚠️ {a}")
if not anomalies:
    print("  ✅ Aucune anomalie détectée")

print()
print("=" * 60)
print("TEST 2 — Recommandations dynamiques")
print("=" * 60)

cas = [
    {
        'nom': 'Burn-out',
        'scores': {'engagement': 75, 'satisfaction': 60, 'stress': 88, 'fit_organisation': 65, 'risque_depart': 40}
    },
    {
        'nom': 'Désengagement',
        'scores': {'engagement': 25, 'satisfaction': 30, 'stress': 55, 'fit_organisation': 45, 'risque_depart': 65}
    },
    {
        'nom': 'Risque départ',
        'scores': {'engagement': 50, 'satisfaction': 45, 'stress': 60, 'fit_organisation': 40, 'risque_depart': 82}
    },
    {
        'nom': 'Profil positif',
        'scores': {'engagement': 80, 'satisfaction': 75, 'stress': 25, 'fit_organisation': 78, 'risque_depart': 15}
    },
]

for c in cas:
    print(f"\nCas : {c['nom']}")
    print(f"  Scores : {c['scores']}")
    niveau = determiner_niveau_risque(c['scores'])
    print(f"  Niveau risque : {niveau}")
    rapides, structurelles, simulation = generer_recommandations(c['scores'])
    print(f"  Actions rapides :")
    for a in rapides:
        print(f"    → {a}")
    print(f"  Actions structurelles :")
    for a in structurelles:
        print(f"    → {a}")
    print(f"  Simulation : {simulation}")
