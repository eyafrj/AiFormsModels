import sys
sys.stdout.reconfigure(encoding='utf-8')
from scoring_engine import analyser_texte

candidats_moyen = [
    "Mon stress est modere, je gere globalement bien ma charge de travail",
    "Je suis peu stresse, ma charge est correcte",
    "Mon niveau de stress est acceptable, je gere bien",
    "Je ressens un stress modere au travail, c est gerable",
    "Je suis assez stresse par moments mais ca reste gerable",
    "Mon stress est present mais pas excessif",
    "Je gere mon stress, parfois c est difficile mais ca va",
    "Je suis stresse mais je m en sors",
]

print("=== RECHERCHE PHRASE ~50 POUR STRESS MOYEN ===")
for t in candidats_moyen:
    s = analyser_texte(t, 'stress')
    aff = round(100 - s, 1)
    flag = " ✅ BON" if 35 <= aff <= 65 else " ❌"
    print(f"affiche={aff:5.1f}{flag} | '{t}'")
