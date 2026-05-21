import sys
sys.stdout.reconfigure(encoding='utf-8')
from scoring_engine import calculer_scores, detecter_anomalies, DIMS_INVERSES_AFFICHAGE

reponses = [
    {'type': 'echelle', 'dimension': 'engagement', 'valeurEchelle': 5, 'texte': 'Je me sens valorise dans mon travail'},
    {'type': 'echelle', 'dimension': 'engagement', 'valeurEchelle': 5, 'texte': 'Je suis fier de travailler ici'},
    {'type': 'oui_non', 'dimension': 'engagement', 'valeurChoix': ['Oui'], 'polarite': 'positive', 'texte': 'Je recommanderais cette entreprise'},
    {'type': 'texte_libre', 'dimension': 'engagement', 'valeurTexte': 'je suis tres alaise et motive par le rythme', 'texte': 'Ce qui vous motive ?'},
]

scores, _ = calculer_scores(reponses)
print("scores internes:", scores)
scores_aff = {k: round(100-v,1) if k in DIMS_INVERSES_AFFICHAGE else v for k,v in scores.items()}
print("scores affichage:", scores_aff)

anomalies = detecter_anomalies(reponses, scores)
print("anomalies:", anomalies)
