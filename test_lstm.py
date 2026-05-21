# -*- coding: utf-8 -*-
"""
Test LSTM Autoencoder dans scoring_engine
"""
from scoring_engine import detecter_anomalies

print("=" * 60)
print("TEST LSTM Autoencoder — Detection anomalies")
print("=" * 60)

cas = [
    {
        'nom': 'Profil normal',
        'reponses': [
            {'type': 'echelle', 'dimension': 'engagement',   'valeurEchelle': 4},
            {'type': 'echelle', 'dimension': 'satisfaction',  'valeurEchelle': 4},
            {'type': 'echelle', 'dimension': 'stress',        'valeurEchelle': 2},
            {'type': 'echelle', 'dimension': 'fit_organisation', 'valeurEchelle': 4},
            {'type': 'echelle', 'dimension': 'risque_depart', 'valeurEchelle': 1},
        ]
    },
    {
        'nom': 'Burn-out (stress extreme + engagement eleve)',
        'reponses': [
            {'type': 'echelle', 'dimension': 'engagement',   'valeurEchelle': 5},
            {'type': 'echelle', 'dimension': 'satisfaction',  'valeurEchelle': 4},
            {'type': 'echelle', 'dimension': 'stress',        'valeurEchelle': 5},
            {'type': 'echelle', 'dimension': 'fit_organisation', 'valeurEchelle': 4},
            {'type': 'echelle', 'dimension': 'risque_depart', 'valeurEchelle': 2},
        ]
    },
    {
        'nom': 'Contradiction (satisfaction haute + risque depart haut)',
        'reponses': [
            {'type': 'echelle', 'dimension': 'engagement',   'valeurEchelle': 5},
            {'type': 'echelle', 'dimension': 'satisfaction',  'valeurEchelle': 5},
            {'type': 'echelle', 'dimension': 'stress',        'valeurEchelle': 1},
            {'type': 'echelle', 'dimension': 'fit_organisation', 'valeurEchelle': 5},
            {'type': 'echelle', 'dimension': 'risque_depart', 'valeurEchelle': 5},
        ]
    },
    {
        'nom': 'Desengagement total',
        'reponses': [
            {'type': 'echelle', 'dimension': 'engagement',   'valeurEchelle': 1},
            {'type': 'echelle', 'dimension': 'satisfaction',  'valeurEchelle': 1},
            {'type': 'echelle', 'dimension': 'stress',        'valeurEchelle': 5},
            {'type': 'echelle', 'dimension': 'fit_organisation', 'valeurEchelle': 1},
            {'type': 'echelle', 'dimension': 'risque_depart', 'valeurEchelle': 5},
        ]
    },
    {
        'nom': 'Texte libre contradictoire',
        'reponses': [
            {'type': 'echelle',    'dimension': 'satisfaction',  'valeurEchelle': 5},
            {'type': 'texte_libre','dimension': 'risque_depart', 'valeurTexte': 'Je pense souvent a quitter cette entreprise'},
            {'type': 'echelle',    'dimension': 'engagement',    'valeurEchelle': 4},
            {'type': 'oui_non',    'dimension': 'stress',        'valeurChoix': ['Oui'],
             'texte': 'Avez-vous du mal a deconnecter ?'},
        ]
    },
]

for c in cas:
    print(f"\nCas : {c['nom']}")
    print("-" * 40)
    anomalies = detecter_anomalies(c['reponses'])
    if anomalies:
        for a in anomalies:
            print(f"  ANOMALIE : {a}")
    else:
        print("  Profil normal - aucune anomalie")
