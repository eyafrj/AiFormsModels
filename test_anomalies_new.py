from scoring_engine import detecter_anomalies

scores_dept = {'engagement': 65, 'satisfaction': 60, 'stress': 35, 'fit_organisation': 62, 'risque_depart': 28}

tests = [
    ("Reponses extremes negatives",
     {'engagement': 5, 'satisfaction': 8, 'stress': 92, 'fit_organisation': 6, 'risque_depart': 91}, None),

    ("Incoherence satisfaction / depart",
     {'engagement': 75, 'satisfaction': 80, 'stress': 30, 'fit_organisation': 70, 'risque_depart': 75}, None),

    ("Profil instable (ecart valeurs)",
     {'engagement': 90, 'satisfaction': 15, 'stress': 85, 'fit_organisation': 20, 'risque_depart': 88}, None),

    ("Ecart vs departement",
     {'engagement': 20, 'satisfaction': 25, 'stress': 80, 'fit_organisation': 22, 'risque_depart': 78}, scores_dept),

    ("Profil normal (aucune anomalie attendue)",
     {'engagement': 68, 'satisfaction': 62, 'stress': 38, 'fit_organisation': 60, 'risque_depart': 30}, scores_dept),
]

for nom, scores, dept in tests:
    result = detecter_anomalies([], scores, dept)
    print(f"\n[{nom}]")
    if result:
        for a in result:
            print(f"  TYPE   : {a['type']}")
            print(f"  TITRE  : {a['titre']}")
            print(f"  DETAIL : {a['detail']}")
            print()
    else:
        print("  ✓  Aucune anomalie")
