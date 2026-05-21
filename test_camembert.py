"""
Test d'efficacité du scoring CamemBERT
Compare les résultats attendus vs prédits
"""
from scoring_engine import analyser_texte, convertir_en_phrase, calculer_scores

print("=" * 60)
print("TEST 1 — Phrases directes CamemBERT")
print("=" * 60)

tests = [
    # (phrase, score_attendu, description)
    ("Je suis très stressé et épuisé",          "élevé ~80-95",  "stress élevé"),
    ("Je gère bien mon stress",                  "faible ~5-25",  "stress faible"),
    ("Je suis un peu fatigué mais ça va",        "moyen ~40-60",  "stress moyen"),
    ("Je suis passionné par mon travail",        "élevé ~80-95",  "engagement élevé"),
    ("Je n'ai plus aucune motivation",           "faible ~5-25",  "engagement faible"),
    ("Je pense souvent à quitter l'entreprise",  "élevé ~80-95",  "risque départ élevé"),
    ("Je suis fidèle à cette entreprise",        "faible ~5-25",  "risque départ faible"),
    ("Mon manager m'écoute et me soutient",      "élevé ~80-95",  "management bon"),
    ("Mon manager est injuste et partial",       "faible ~5-25",  "management mauvais"),
    ("Je suis satisfait de mon poste",           "élevé ~80-95",  "satisfaction élevée"),
]

correct = 0
for phrase, attendu, desc in tests:
    score = analyser_texte(phrase)
    niveau = "élevé" if score > 65 else "faible" if score < 35 else "moyen"
    ok = "✅" if attendu.split()[0] == niveau else "❌"
    if ok == "✅": correct += 1
    print(f"{ok} {desc}")
    print(f"   Phrase  : '{phrase}'")
    print(f"   Score   : {score}/100 ({niveau})")
    print(f"   Attendu : {attendu}")
    print()

print(f"Résultat : {correct}/{len(tests)} correct(s)")

print()
print("=" * 60)
print("TEST 2 — Conversion Likert → phrase → CamemBERT")
print("=" * 60)

likert_tests = [
    {'type': 'echelle', 'dimension': 'stress',      'valeurEchelle': 5, 'texte': 'Mon stress'},
    {'type': 'echelle', 'dimension': 'stress',      'valeurEchelle': 1, 'texte': 'Mon stress'},
    {'type': 'echelle', 'dimension': 'engagement',  'valeurEchelle': 5, 'texte': 'Mon engagement'},
    {'type': 'echelle', 'dimension': 'engagement',  'valeurEchelle': 1, 'texte': 'Mon engagement'},
    {'type': 'echelle', 'dimension': 'satisfaction', 'valeurEchelle': 5, 'texte': 'Ma satisfaction'},
    {'type': 'echelle', 'dimension': 'satisfaction', 'valeurEchelle': 1, 'texte': 'Ma satisfaction'},
]

for r in likert_tests:
    phrase = convertir_en_phrase(r)
    score  = analyser_texte(phrase)
    print(f"Likert {r['valeurEchelle']}/5 ({r['dimension']})")
    print(f"  → Phrase : '{phrase}'")
    print(f"  → Score  : {score}/100")
    print()

print()
print("=" * 60)
print("TEST 3 — Simulation enquête complète")
print("=" * 60)

reponses_test = [
    {'type': 'echelle',    'dimension': 'engagement',  'valeurEchelle': 4},
    {'type': 'echelle',    'dimension': 'satisfaction', 'valeurEchelle': 3},
    {'type': 'echelle',    'dimension': 'stress',       'valeurEchelle': 5},
    {'type': 'texte_libre','dimension': 'stress',       'valeurTexte': 'Je suis débordé et épuisé'},
    {'type': 'oui_non',    'dimension': 'stress',       'valeurChoix': ['Oui'],
     'texte': "Avez-vous du mal à déconnecter ?"},
    {'type': 'choix_unique','dimension': 'risque_depart','valeurChoix': ['Charge de travail'],
     'texte': "Principale source de stress ?"},
]

scores, _ = calculer_scores(reponses_test)

print("Réponses simulées :")
print("  Q1 Engagement  : 4/5")
print("  Q2 Satisfaction: 3/5")
print("  Q3 Stress      : 5/5")
print("  Q4 Texte       : 'Je suis débordé et épuisé'")
print("  Q5 Oui/Non     : Oui (du mal à déconnecter)")
print("  Q6 Choix       : Charge de travail")
print()
print("Scores calculés par CamemBERT :")
for dim, score in scores.items():
    niveau = "🔴 élevé" if score > 65 else "🟢 faible" if score < 35 else "🟡 moyen"
    print(f"  {dim:20s} : {score}/100  {niveau}")
