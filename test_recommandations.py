# -*- coding: utf-8 -*-
"""
Test recommandations Mistral avec profil + historique
"""
from scoring_engine import generer_recommandations

print("=" * 60)
print("TEST Recommandations Mistral")
print("=" * 60)

cas = [
    {
        'nom': 'Employe en burn-out progressif',
        'scores': {
            'engagement': 25, 'satisfaction': 35,
            'stress': 88, 'fit_organisation': 60, 'risque_depart': 65
        },
        'profil': {
            'poste': 'Developpeur',
            'typeContrat': 'CDI',
            'anciennete_mois': 24,
            'performance': 3,
            'salaire': 3500
        },
        'historique': [
            {'date': '2026-01-15', 'scores': {'engagement': 65, 'satisfaction': 60, 'stress': 45, 'risque_depart': 20}},
            {'date': '2026-02-20', 'scores': {'engagement': 45, 'satisfaction': 50, 'stress': 65, 'risque_depart': 35}},
            {'date': '2026-03-21', 'scores': {'engagement': 25, 'satisfaction': 35, 'stress': 88, 'risque_depart': 65}},
        ]
    },
    {
        'nom': 'Employe avec risque depart eleve',
        'scores': {
            'engagement': 50, 'satisfaction': 45,
            'stress': 55, 'fit_organisation': 35, 'risque_depart': 82
        },
        'profil': {
            'poste': 'Analyste',
            'typeContrat': 'CDD',
            'anciennete_mois': 8,
            'performance': 4,
            'salaire': 2800
        },
        'historique': [
            {'date': '2026-02-10', 'scores': {'engagement': 60, 'satisfaction': 55, 'stress': 40, 'risque_depart': 55}},
            {'date': '2026-03-21', 'scores': {'engagement': 50, 'satisfaction': 45, 'stress': 55, 'risque_depart': 82}},
        ]
    },
    {
        'nom': 'Profil positif stable',
        'scores': {
            'engagement': 82, 'satisfaction': 78,
            'stress': 22, 'fit_organisation': 80, 'risque_depart': 15
        },
        'profil': {
            'poste': 'Manager',
            'typeContrat': 'CDI',
            'anciennete_mois': 60,
            'performance': 5,
            'salaire': 6000
        },
        'historique': [
            {'date': '2026-01-15', 'scores': {'engagement': 78, 'satisfaction': 75, 'stress': 25, 'risque_depart': 18}},
            {'date': '2026-03-21', 'scores': {'engagement': 82, 'satisfaction': 78, 'stress': 22, 'risque_depart': 15}},
        ]
    },
]

for c in cas:
    print(f"\nCas : {c['nom']}")
    print(f"Scores : {c['scores']}")
    print(f"Profil : {c['profil']['poste']} | {c['profil']['typeContrat']} | {c['profil']['anciennete_mois']} mois")
    print("-" * 40)

    rapides, structurelles, simulation = generer_recommandations(
        c['scores'],
        c['profil'],
        c['historique']
    )

    print("Actions rapides :")
    for a in rapides:
        print(f"  -> {a}")

    print("Actions structurelles :")
    for a in structurelles:
        print(f"  -> {a}")

    print(f"Simulation : {simulation}")
