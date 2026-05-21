import json

def build_documents():
    docs = []

    # ─────────────────────────────
    # 1. DEFINITIONS
    # ─────────────────────────────
    dims = [
        ("stress", "Le stress correspond à une surcharge mentale ou émotionnelle au travail.\nScore HAUT = mauvais (burn-out). Score BAS = bon (sérénité).\nEffets : fatigue chronique, burn-out, baisse de performance, absentéisme."),
        ("engagement", "L'engagement représente le niveau de motivation et d'implication de l'employé.\nScore HAUT = bon (très motivé). Score BAS = mauvais (désengagé).\nFacteurs : sens au travail, autonomie, reconnaissance, évolution."),
        ("satisfaction", "La satisfaction mesure le bien-être global de l'employé dans son poste.\nScore HAUT = bon (épanoui). Score BAS = mauvais (insatisfait).\nFacteurs : salaire, conditions, relations, équilibre vie pro/perso."),
        ("risque_depart", "Le risque de départ mesure la probabilité que l'employé quitte l'entreprise.\nScore HAUT = mauvais (veut partir). Score BAS = bon (loyal).\nFacteurs : manque d'évolution, insatisfaction, opportunités externes."),
        ("fit_organisation", "Le fit organisationnel mesure l'alignement entre l'employé et la culture d'entreprise.\nScore HAUT = bon (aligné). Score BAS = mauvais (désaligné).\nFacteurs : valeurs, vision, culture, management."),
    ]
    for dim, content in dims:
        docs.append({
            "id": f"def_{dim}",
            "page_content": f"DÉFINITION — {dim.upper()}\n\n{content}",
            "metadata": {"type": "definition", "dimension": dim}
        })

    # ─────────────────────────────
    # 2. REGLES DE SCORING
    # ─────────────────────────────
    regles = [
        ("stress_critique",    "stress",           "Si stress > 85 :\nDiagnostic : burn-out imminent, urgence absolue.\nSignes : fatigue extrême, surcharge mentale, incapacité à déconnecter.\nActions immédiates :\n- entretien individuel urgent sous 48h\n- retirer 2 projets secondaires cette semaine\n- imposer des pauses obligatoires\nActions structurelles :\n- audit de charge sur 3 mois\n- redistribution 30% des tâches à un junior\n- suivi médical si nécessaire\nSimulation : stress estimé -20pts dans 3 mois.",  85, 100),
        ("stress_eleve",       "stress",           "Si stress entre 70 et 85 :\nDiagnostic : stress élevé, risque de burn-out à moyen terme.\nActions immédiates :\n- suivi hebdomadaire manager/employé\n- réduire pression sur les délais\nActions structurelles :\n- réorganiser les priorités\n- proposer du télétravail partiel\nSimulation : stress estimé -15pts dans 3 mois.",   70, 85),
        ("stress_modere",      "stress",           "Si stress entre 40 et 70 :\nDiagnostic : stress modéré, surveiller l'évolution.\nActions : point mensuel, identifier les sources de pression.",  40, 70),
        ("stress_faible",      "stress",           "Si stress < 40 :\nDiagnostic : employé serein, peu ou pas stressé. Profil positif.\nAction : maintenir les conditions actuelles, valoriser.",  0, 40),

        ("engagement_critique","engagement",       "Si engagement < 25 :\nDiagnostic : désengagement critique, risque de départ imminent.\nActions immédiates :\n- entretien individuel urgent\n- identifier les causes profondes\nActions structurelles :\n- redéfinir le poste\n- proposer un nouveau projet stimulant\nSimulation : engagement estimé +20pts dans 3 mois.",  0, 25),
        ("engagement_faible",  "engagement",       "Si engagement entre 25 et 40 :\nDiagnostic : désengagement modéré.\nActions :\n- redonner du sens au travail\n- augmenter l'autonomie\n- réduire le micro-management\nSimulation : engagement estimé +15pts dans 3 mois.",  25, 40),
        ("engagement_moyen",   "engagement",       "Si engagement entre 40 et 65 :\nDiagnostic : engagement moyen, marge de progression.\nActions : feedback régulier, projet transversal, reconnaissance.",  40, 65),
        ("engagement_eleve",   "engagement",       "Si engagement > 65 :\nDiagnostic : employé engagé et motivé. Profil positif.\nAction : maintenir, proposer évolution, rôle de mentor.",  65, 100),

        ("risque_depart_critique","risque_depart", "Si risque_depart > 70 :\nDiagnostic : risque de départ élevé, intervention urgente.\nActions immédiates :\n- entretien de rétention dans les 48h\n- préparer 2 scénarios d'évolution\n- reconnaissance écrite formelle\nActions structurelles :\n- plan de carrière sur 12 mois\n- revalorisation salariale si possible\nSimulation : risque_depart estimé -25pts dans 3 mois.",  70, 100),
        ("risque_depart_modere","risque_depart",   "Si risque_depart entre 50 et 70 :\nDiagnostic : risque modéré, surveiller.\nActions :\n- discussion carrière\n- améliorer conditions\n- proposer formation ou évolution\nSimulation : risque_depart estimé -15pts dans 3 mois.",  50, 70),
        ("risque_depart_faible","risque_depart",   "Si risque_depart < 50 :\nDiagnostic : employé loyal, peu de risque de départ.\nAction : maintenir engagement, reconnaître la fidélité.",  0, 50),

        ("satisfaction_faible","satisfaction",     "Si satisfaction < 35 :\nDiagnostic : insatisfaction élevée.\nActions :\n- identifier les sources d'insatisfaction\n- améliorer conditions de travail\n- revoir la rémunération si possible\nSimulation : satisfaction estimée +20pts dans 3 mois.",  0, 35),
        ("satisfaction_moyenne","satisfaction",    "Si satisfaction entre 35 et 65 :\nDiagnostic : satisfaction moyenne.\nActions : améliorer l'équilibre vie pro/perso, feedback régulier.",  35, 65),
        ("satisfaction_elevee","satisfaction",     "Si satisfaction > 65 :\nDiagnostic : employé satisfait. Profil positif.\nAction : maintenir, proposer évolution.",  65, 100),

        ("fit_faible",         "fit_organisation", "Si fit_organisation < 35 :\nDiagnostic : désalignement culturel fort.\nActions :\n- clarifier les valeurs et attentes\n- entretien d'alignement\n- ajustement du poste si possible\nSimulation : fit estimé +15pts dans 3 mois.",  0, 35),
        ("fit_moyen",          "fit_organisation", "Si fit_organisation entre 35 et 65 :\nDiagnostic : alignement partiel.\nActions : renforcer la culture d'entreprise, team building.",  35, 65),
        ("fit_eleve",          "fit_organisation", "Si fit_organisation > 65 :\nDiagnostic : employé bien aligné avec la culture.\nAction : valoriser, proposer rôle ambassadeur.",  65, 100),
    ]
    for id_, dim, content, smin, smax in regles:
        docs.append({
            "id": id_,
            "page_content": f"RÈGLE SCORING — {dim.upper()}\n\n{content}",
            "metadata": {"type": "regle_scoring", "dimension": dim, "score_min": smin, "score_max": smax}
        })

    # ─────────────────────────────
    # 3. RECOMMANDATIONS
    # ─────────────────────────────
    recos = [
        ("reco_burnout", "stress", "RECOMMANDATION — PROFIL BURN-OUT (stress > 85)\n\nActions rapides :\n- Bloquer 2h vendredi pour débriefer la charge en tête-à-tête\n- Retirer 1 projet secondaire de la liste de priorités\n- Imposer une déconnexion totale le week-end\n\nActions structurelles :\n- Redistribuer 30% des tâches récurrentes à un junior\n- Instaurer un point hebdo de 15min manager/employé\n- Proposer un accompagnement psychologique si nécessaire"),
        ("reco_stress_eleve", "stress", "RECOMMANDATION — STRESS ÉLEVÉ (70-85)\n\nActions rapides :\n- Réduire les réunions non essentielles\n- Clarifier les priorités de la semaine\n\nActions structurelles :\n- Télétravail 2j/semaine\n- Révision des objectifs trimestriels"),
        ("reco_desengagement", "engagement", "RECOMMANDATION — DÉSENGAGEMENT (engagement < 40)\n\nActions rapides :\n- Confier un mini-projet transversal choisi par l'employé\n- Entretien individuel pour comprendre les causes\n\nActions structurelles :\n- Révision du poste et des responsabilités\n- Programme de montée en compétence sur 90 jours"),
        ("reco_retention", "risque_depart", "RECOMMANDATION — RÉTENTION (risque_depart > 70)\n\nActions rapides :\n- Entretien de rétention dans les 48h\n- Reconnaissance écrite formelle pour un projet récent\n\nActions structurelles :\n- Plan de carrière sur 12 mois avec jalons trimestriels\n- Proposition d'avenant ou promotion dans 60 jours"),
        ("reco_insatisfaction", "satisfaction", "RECOMMANDATION — INSATISFACTION (satisfaction < 35)\n\nActions rapides :\n- Identifier les 3 principales sources d'insatisfaction\n- Amélioration rapide d'une condition de travail\n\nActions structurelles :\n- Révision de la rémunération\n- Amélioration de l'équilibre vie pro/perso"),
        ("reco_fit_faible", "fit_organisation", "RECOMMANDATION — DÉSALIGNEMENT CULTUREL (fit < 35)\n\nActions rapides :\n- Entretien d'alignement sur les valeurs\n- Clarifier les attentes mutuelles\n\nActions structurelles :\n- Ajustement du poste vers une mission plus alignée\n- Intégration dans des projets transversaux"),
    ]
    for id_, dim, content in recos:
        docs.append({
            "id": id_,
            "page_content": content,
            "metadata": {"type": "recommandation", "dimension": dim}
        })

    # ─────────────────────────────
    # 4. COMBINAISONS COMPLEXES
    # ─────────────────────────────
    combos = [
        ("combo_burnout_masque",
         "COMBINAISON — BURN-OUT MASQUÉ\nCondition : engagement > 70 ET stress > 80\n\nProfil : L'employé est très motivé mais épuisé. Il surinvestit jusqu'à l'effondrement.\nRisques : arrêt maladie, départ brutal, effondrement soudain.\nActions :\n- Réduire la charge immédiatement même si l'employé refuse\n- Imposer des pauses\n- Suivi RH rapproché bi-mensuel",
         ["engagement", "stress"]),
        ("combo_depart_cache",
         "COMBINAISON — DÉPART CACHÉ\nCondition : satisfaction > 70 ET risque_depart > 65\n\nProfil : L'employé semble satisfait mais envisage de partir (opportunité externe).\nInterprétation : insatisfaction non exprimée ou offre externe attractive.\nActions :\n- Entretien de rétention discret\n- Discussion sur les perspectives d'évolution",
         ["satisfaction", "risque_depart"]),
        ("combo_desalignement_engage",
         "COMBINAISON — DÉSALIGNEMENT CULTUREL MALGRÉ ENGAGEMENT\nCondition : fit_organisation < 25 ET engagement > 75\n\nProfil : L'employé est motivé mais ne se reconnaît pas dans la culture.\nRisque : départ vers une entreprise plus alignée avec ses valeurs.\nActions :\n- Clarifier les valeurs communes\n- Proposer un rôle plus autonome",
         ["fit_organisation", "engagement"]),
        ("combo_stress_satisfaction",
         "COMBINAISON — STRESS ÉLEVÉ MALGRÉ SATISFACTION\nCondition : satisfaction > 75 ET stress > 75\n\nProfil : L'employé normalise le stress. Burn-out silencieux possible.\nActions :\n- Analyse RH approfondie\n- Ne pas se fier uniquement à la satisfaction déclarée",
         ["satisfaction", "stress"]),
        ("combo_depart_desengagement",
         "COMBINAISON — DÉPART + DÉSENGAGEMENT\nCondition : risque_depart > 65 ET engagement < 35\n\nProfil : Situation critique. L'employé est désengagé ET prêt à partir.\nActions urgentes :\n- Entretien de rétention immédiat\n- Proposition concrète d'évolution sous 2 semaines",
         ["risque_depart", "engagement"]),
        ("combo_profil_exemplaire",
         "COMBINAISON — PROFIL EXEMPLAIRE\nCondition : stress < 30 ET engagement > 70 ET satisfaction > 65\n\nProfil : Employé épanoui, performant, loyal.\nActions :\n- Valoriser et reconnaître publiquement\n- Proposer un rôle de mentor ou de leader\n- Préparer une évolution de carrière",
         ["stress", "engagement", "satisfaction"]),
    ]
    for id_, content, dims_list in combos:
        docs.append({
            "id": id_,
            "page_content": content,
            "metadata": {"type": "combinaison", "dimensions": dims_list}
        })

    # ─────────────────────────────
    # 5. ANOMALIES
    # ─────────────────────────────
    anomalies = [
        ("anomaly_reponses_extremes_neg",
         "ANOMALIE — RÉPONSES EXTRÊMEMENT NÉGATIVES\nCondition : 3+ dimensions avec score < 10\n\nInterprétation : biais de réponse ou détresse sévère.\nAction : vérifier la sincérité des réponses + entretien RH urgent."),
        ("anomaly_reponses_extremes_pos",
         "ANOMALIE — RÉPONSES EXTRÊMEMENT POSITIVES\nCondition : 3+ dimensions avec score > 90\n\nInterprétation : désirabilité sociale ou questionnaire non sérieux.\nAction : recontacter l'employé pour validation."),
        ("anomaly_profil_instable",
         "ANOMALIE — PROFIL INSTABLE\nCondition : écart > 70pts entre les dimensions\n\nInterprétation : situation fragmentée, incohérences importantes.\nAction : analyse RH approfondie, entretien individuel."),
        ("anomaly_lstm",
         "ANOMALIE — PROFIL STATISTIQUEMENT INHABITUEL\nDétecté par le modèle LSTM Autoencoder.\n\nInterprétation : profil qui s'écarte significativement des patterns habituels.\nAction : attention particulière des RH, investigation recommandée."),
    ]
    for id_, content in anomalies:
        docs.append({
            "id": id_,
            "page_content": content,
            "metadata": {"type": "anomalie"}
        })

    # ─────────────────────────────
    # 6. CAS REELS
    # ─────────────────────────────
    cas = [
        ("cas_ingenieur_burnout",
         "CAS RÉEL — INGÉNIEUR SENIOR EN BURN-OUT\nProfil : stress=90, engagement=80, risque_depart=75\nCause : manque d'évolution + surcharge projet.\nSolution appliquée : promotion + réduction charge + nouveau challenge.\nRésultat : stress -25pts, risque_depart -30pts en 3 mois."),
        ("cas_commercial_depart",
         "CAS RÉEL — COMMERCIAL PRÊT À PARTIR\nProfil : risque_depart=85, satisfaction=30, engagement=40\nCause : absence de reconnaissance + salaire non compétitif.\nSolution : revalorisation salariale + plan de carrière formalisé.\nRésultat : risque_depart -40pts en 3 mois."),
        ("cas_developpeur_desaligne",
         "CAS RÉEL — DÉVELOPPEUR DÉSALIGNÉ\nProfil : fit_organisation=20, engagement=75, stress=45\nCause : valeurs personnelles incompatibles avec la culture startup.\nSolution : transfert vers équipe R&D plus autonome.\nRésultat : fit +30pts, engagement maintenu."),
        ("cas_manager_silencieux",
         "CAS RÉEL — MANAGER BURN-OUT SILENCIEUX\nProfil : satisfaction=80, stress=85, engagement=90\nCause : surinvestissement, normalisation du stress.\nSolution : coaching + réduction responsabilités temporaire.\nRésultat : stress -20pts sans perte d'engagement."),
    ]
    for id_, content in cas:
        docs.append({
            "id": id_,
            "page_content": content,
            "metadata": {"type": "cas_reel"}
        })

    # ─────────────────────────────
    # 7. NIVEAUX DE RISQUE
    # ─────────────────────────────
    docs.append({
        "id": "niveau_risque_eleve",
        "page_content": "NIVEAU DE RISQUE — ÉLEVÉ\n\nConditions déclenchantes :\n- risque_depart >= 70\n- stress >= 85\n- satisfaction <= 15\n\nSignification : intervention RH urgente requise.\nDélai d'action recommandé : 48h maximum.",
        "metadata": {"type": "niveau_risque", "niveau": "eleve"}
    })
    docs.append({
        "id": "niveau_risque_moyen",
        "page_content": "NIVEAU DE RISQUE — MOYEN\n\nConditions : score de risque pondéré entre 35 et 65.\nSignification : situation à surveiller, actions préventives recommandées.\nDélai d'action recommandé : 2 semaines.",
        "metadata": {"type": "niveau_risque", "niveau": "moyen"}
    })
    docs.append({
        "id": "niveau_risque_faible",
        "page_content": "NIVEAU DE RISQUE — FAIBLE\n\nConditions : score de risque pondéré < 35.\nSignification : employé en bonne situation.\nAction : maintenir les conditions, suivi trimestriel.",
        "metadata": {"type": "niveau_risque", "niveau": "faible"}
    })

    return docs


# ─────────────────────────────
# EXPORT JSON
# ─────────────────────────────
docs = build_documents()

with open("rh_documents.json", "w", encoding="utf-8") as f:
    json.dump(docs, f, indent=2, ensure_ascii=False)

print(f"✅ {len(docs)} documents RH générés → rh_documents.json")
