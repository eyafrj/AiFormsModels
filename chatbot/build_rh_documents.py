import json

def build_documents():
    docs = []

    # ─── 1. DEFINITIONS ───────────────────────────────────────────────────────
    definitions = [
        ("def_stress", "stress", """Le stress correspond à une surcharge mentale ou émotionnelle au travail.
Score : 0 = serein, 100 = burn-out total.
Effets : fatigue chronique, baisse de performance, absentéisme, burn-out.
Seuils : <25 = faible (bon), 25-50 = modéré, 50-70 = élevé, 70-85 = critique, >85 = burn-out imminent."""),
        ("def_engagement", "engagement", """L'engagement représente le niveau de motivation, d'implication et de sens au travail.
Score : 0 = démotivé total, 100 = passionné et très investi.
Effets d'un faible engagement : absentéisme, qualité dégradée, risque de départ.
Seuils : <25 = désengagement critique, 25-40 = faible, 40-65 = modéré, 65-80 = bon, >80 = excellent."""),
        ("def_satisfaction", "satisfaction", """La satisfaction mesure le bien-être global de l'employé dans son poste et son entreprise.
Score : 0 = très insatisfait, 100 = épanoui.
Facteurs : rémunération, conditions de travail, relations, reconnaissance, équilibre vie pro/perso.
Seuils : <20 = critique, 20-40 = faible, 40-65 = moyen, 65-80 = bon, >80 = excellent."""),
        ("def_risque_depart", "risque_depart", """Le risque de départ mesure la probabilité qu'un employé quitte l'entreprise.
Score : 0 = très loyal, 100 = départ imminent.
Facteurs : manque de reconnaissance, absence d'évolution, mauvaises conditions, offres externes.
Seuils : <25 = très loyal, 25-50 = stable, 50-70 = à surveiller, 70-85 = risque élevé, >85 = départ imminent."""),
        ("def_fit_organisation", "fit_organisation", """Le fit organisationnel mesure l'alignement entre l'employé et la culture/valeurs de l'entreprise.
Score : 0 = désalignement total, 100 = parfaitement aligné.
Effets d'un faible fit : sentiment d'exclusion, démotivation, conflit de valeurs.
Seuils : <25 = désalignement critique, 25-40 = faible, 40-65 = moyen, 65-80 = bon, >80 = excellent."""),
    ]
    for id_, dim, content in definitions:
        docs.append({"id": id_, "page_content": content.strip(), "metadata": {"type": "definition", "dimension": dim}})

    # ─── 2. REGLES DE SCORING ─────────────────────────────────────────────────
    def rule(id_, dim, seuil, content, short, smin=None, smax=None):
        return {"id": id_, "page_content": content.strip(), "metadata": {
            "type": "regle_scoring", "dimension": dim, "seuil": seuil,
            "score_min": smin, "score_max": smax, "short_summary": short
        }}

    docs += [
        rule("stress_burnout", "stress", "burnout", """Règle : stress > 85 → burn-out imminent.
Diagnostic : épuisement total, incapacité à déconnecter, surcharge extrême.
Signes : fatigue chronique, erreurs fréquentes, irritabilité, absentéisme.
Actions immédiates : entretien individuel urgent sous 48h, retirer 2 projets secondaires, imposer une pause.
Actions structurelles : audit de charge sur 3 mois, redistribution 30% des tâches, suivi médical si nécessaire.
Simulation : stress estimé -20 à -25 pts dans 3 mois.""",
             "Stress > 85 = burn-out imminent. Actions : entretien 48h, retirer projets, imposer pause.", smin=85),

        rule("stress_critique", "stress", "critique", """Règle : stress entre 70 et 85 → stress critique.
Diagnostic : surcharge élevée, risque de burn-out à moyen terme.
Actions immédiates : suivi hebdomadaire, réduire pression, réorganiser les priorités.
Actions structurelles : point mensuel manager/employé, révision de la charge de travail.
Simulation : stress estimé -15 pts dans 3 mois.""",
             "Stress 70-85 = critique. Actions : suivi hebdo, réduire pression.", smin=70, smax=85),

        rule("stress_eleve", "stress", "eleve", """Règle : stress entre 50 et 70 → stress élevé.
Diagnostic : pression notable, à surveiller.
Actions : point bimensuel, identifier les sources de stress, proposer des outils de gestion.""",
             "Stress 50-70 = élevé. Actions : point bimensuel, identifier sources.", smin=50, smax=70),

        rule("engagement_critique", "engagement", "critique", """Règle : engagement < 25 → désengagement critique.
Diagnostic : employé totalement démotivé, risque de départ ou d'absentéisme élevé.
Actions immédiates : entretien individuel urgent, identifier les causes profondes.
Actions structurelles : redéfinir le poste, proposer un nouveau projet stimulant.
Simulation : engagement estimé +15 à +20 pts dans 3 mois.""",
             "Engagement < 25 = critique. Actions : entretien urgent, redéfinir poste.", smax=25),

        rule("engagement_faible", "engagement", "faible", """Règle : engagement entre 25 et 40 → désengagement modéré.
Diagnostic : motivation insuffisante, implication limitée.
Actions : redonner du sens, augmenter l'autonomie, réduire le micro-management, feedback positif.
Simulation : engagement estimé +10 à +15 pts dans 3 mois.""",
             "Engagement 25-40 = faible. Actions : redonner sens, autonomie, feedback.", smin=25, smax=40),

        rule("risque_depart_imminent", "risque_depart", "imminent", """Règle : risque_depart > 85 → départ imminent.
Diagnostic : employé prêt à quitter, probablement en recherche active.
Actions immédiates : entretien de rétention dans les 24h, préparer 2 scénarios d'évolution.
Actions structurelles : avenant avec nouvelle mission ou promotion dans 30 jours, plan carrière 12 mois.
Simulation : risque_depart estimé -25 pts dans 3 mois si actions appliquées.""",
             "Risque départ > 85 = imminent. Actions : entretien 24h, 2 scénarios évolution.", smin=85),

        rule("risque_depart_eleve", "risque_depart", "eleve", """Règle : risque_depart entre 70 et 85 → risque élevé.
Diagnostic : employé envisage sérieusement de partir.
Actions immédiates : entretien individuel urgent, reconnaissance formelle du travail accompli.
Actions structurelles : plan de carrière personnalisé, revalorisation salariale si possible.
Simulation : risque_depart estimé -15 à -20 pts dans 3 mois.""",
             "Risque départ 70-85 = élevé. Actions : entretien urgent, reconnaissance, plan carrière.", smin=70, smax=85),

        rule("risque_depart_modere", "risque_depart", "modere", """Règle : risque_depart entre 50 et 70 → risque modéré.
Diagnostic : employé instable, surveiller les signaux faibles.
Actions : feedback régulier, proposer évolution, améliorer conditions de travail.""",
             "Risque départ 50-70 = modéré. Actions : feedback, évolution, conditions.", smin=50, smax=70),

        rule("satisfaction_critique", "satisfaction", "critique", """Règle : satisfaction < 20 → insatisfaction critique.
Diagnostic : employé très malheureux, risque de départ ou conflit.
Actions immédiates : entretien d'urgence, identifier les sources d'insatisfaction.
Actions structurelles : plan d'amélioration des conditions, révision rémunération si nécessaire.""",
             "Satisfaction < 20 = critique. Actions : entretien urgent, identifier sources.", smax=20),

        rule("satisfaction_faible", "satisfaction", "faible", """Règle : satisfaction entre 20 et 40 → satisfaction faible.
Diagnostic : employé peu satisfait, risque de désengagement.
Actions : améliorer les conditions, reconnaissance, flexibilité, écoute active.""",
             "Satisfaction 20-40 = faible. Actions : conditions, reconnaissance, flexibilité.", smin=20, smax=40),

        rule("fit_critique", "fit_organisation", "critique", """Règle : fit_organisation < 25 → désalignement critique.
Diagnostic : employé ne se reconnaît pas dans la culture ou les valeurs de l'entreprise.
Actions immédiates : entretien d'alignement, clarifier les valeurs communes.
Actions structurelles : programme d'intégration culturelle, ajustement du poste.""",
             "Fit org < 25 = critique. Actions : entretien alignement, clarifier valeurs.", smax=25),

        rule("profil_exemplaire", "stress", "exemplaire", """Règle : stress < 20 ET engagement > 70 → profil exemplaire.
Diagnostic : employé épanoui, performant, peu stressé.
Actions : valoriser, proposer un rôle de mentor, plan d'évolution vers leadership.
Risque : ne pas reconnaître → risque de départ vers la concurrence.""",
             "Stress < 20 ET engagement > 70 = exemplaire. Actions : valoriser, mentor, leadership."),
    ]

    # ─── 3. INTENTS ───────────────────────────────────────────────────────────
    docs += [
        {"id": "intent_diagnostic_stress", "page_content": """Intent : DIAGNOSTIC STRESS
Quand utiliser : L'utilisateur demande pourquoi cet employé est stressé ou quel est le diagnostic.
Approche :
1. Vérifier le score de stress et son seuil
2. Corréler avec engagement, satisfaction, risque_depart, fit_organisation
3. Identifier les causes potentielles (surcharge, manque de reconnaissance, conflits)
4. Proposer diagnostic détaillé avec causes racines
Exemple : Employé stressé 80 + engagement élevé 75 = burn-out masqué. Cause : surcharge non reconnue.""".strip(),
         "metadata": {"type": "intent", "nom": "diagnostic_stress", "action": "analyser"}},

        {"id": "intent_diagnostic_depart", "page_content": """Intent : DIAGNOSTIC RISQUE DEPART
Quand utiliser : L'utilisateur demande pourquoi cet employé risque de partir.
Approche :
1. Vérifier risque_depart score et seuil
2. Corréler avec satisfaction, engagement, fit_organisation, stress
3. Identifier driver principal : reconnaissance, évolution, conditions, offres externes
4. Évaluer urgence : imminent sous 48h, élevé sous 1 semaine, modéré sous 1 mois
Exemple : Risque départ 80 + satisfaction 25 + engagement 35 = départ probable dans 2-4 semaines.""".strip(),
         "metadata": {"type": "intent", "nom": "diagnostic_depart", "action": "analyser"}},

        {"id": "intent_recommandation_rapide", "page_content": """Intent : RECOMMANDATION RAPIDE
Quand utiliser : L'utilisateur demande que faire ou quelles actions immédiates prendre.
Approche :
1. Identifier le problème principal (stress, engagement, départ, satisfaction)
2. Actions immédiates (cette semaine) : entretien, retrait projet, reconnaissance
3. Actions structurelles (3-6 mois) : plan carrière, promotion, changement conditions
4. Lister par ordre de priorité et délai
Format : Cette semaine : XXX / Ce mois : YYY / 3 mois : ZZZ""".strip(),
         "metadata": {"type": "intent", "nom": "recommandation_rapide", "action": "recommander"}},

        {"id": "intent_explication_seuil", "page_content": """Intent : EXPLICATION SEUIL
Quand utiliser : L'utilisateur demande pourquoi ce seuil ou que signifie ce score.
Approche :
1. Donner la définition du seuil (ex: 70-85 = stress critique)
2. Expliquer les risques associés
3. Donner des signes à observer
4. Proposer actions de suivi
Exemple : Stress 75 = critique. Risques : burn-out à 3 mois, absentéisme, erreurs. Signes : fatigue, irritabilité.""".strip(),
         "metadata": {"type": "intent", "nom": "explication_seuil", "action": "expliquer"}},

        {"id": "intent_combinaison_profiles", "page_content": """Intent : ANALYSE COMBINAISON DE PROFILS
Quand utiliser : Plusieurs dimensions hors seuil simultanément.
Approche :
1. Analyser chaque dimension individuellement
2. Identifier les corrélations dangereuses (stress + engagement élevés = burn-out masqué)
3. Détecter les profils paradoxaux (très satisfait mais haut risque départ)
4. Proposer diagnostic holistique et actions coordonnées
Exemple : Stress 85 + engagement 80 + satisfaction 70 = burn-out masqué engagé. Risque d'arrêt brutal.""".strip(),
         "metadata": {"type": "intent", "nom": "combinaison_profiles", "action": "analyser"}},
    ]

    return docs


docs_part1 = build_documents()
print(f"Part 1 : {len(docs_part1)} documents (définitions + règles + intents)")


def build_documents_part2():
    docs = []

    # ─── 4. FAQ MANAGER ───────────────────────────────────────────────────────
    docs += [
        {"id": "faq_silence_employe", "page_content": """FAQ : Que faire si un employé est silencieux ou peu communicatif ?
Signes d'alerte : retrait social, participation minimale, congés soudains.
Risques : burn-out silencieux, dépression, conflit non résolu, désaccord avec direction.
Actions recommandées :
1. Proposer café ou déjeuner informel, montrer l'écoute
2. Poser questions ouvertes : Comment ça va vraiment ? Y a-t-il des obstacles ?
3. Écouter plus que parler : silence, reformulation, empathie
4. Ne pas forcer : proposer point régulier sans agenda caché
5. Observer les changements : baisse performance, absences fréquentes
6. Documenter : signaux, dates, actions prises pour suivi RH""".strip(),
         "metadata": {"type": "faq_manager", "categorie": "communication", "priorite": "haute"}},

        {"id": "faq_detecter_burnout", "page_content": """FAQ : Comment détecter un burn-out avant qu'il ne soit trop tard ?
Score questionnaire : stress > 85, mais signes physiques parfois absents à ce stade.
Signes visibles avant burn-out (score 70-85) :
COMPORTEMENT : travaille tard régulièrement, refuse congés, devient irritable, erreurs inhabituelles, baisse qualité.
PHYSIQUE : fatigue chronique, maux de tête fréquents, absentéisme croissant.
ÉMOTIONNEL : perte d'enthousiasme, sentiment d'impuissance, cynisme, détachement.
Actions de détection systématique :
1. Points réguliers hebdomadaires pour risque, mensuels standard
2. Questionnaires RH anonymes (engagement, stress, satisfaction)
3. Observation patterns : absences, heures travail, interactions sociales
Actions immédiates si signes détectés :
- Entretien urgent sous 24-48h
- Retirer immédiatement 1-2 projets
- Imposer pause : jour repos, congé
- Suivi hebdo jusqu'à stabilisation""".strip(),
         "metadata": {"type": "faq_manager", "categorie": "sante_mentale", "priorite": "critique"}},

        {"id": "faq_entretien_retention", "page_content": """FAQ : Comment mener un entretien de rétention efficace ?
Contexte : employé à risque de départ (score > 65).
PREPARATION : vérifier scores, analyser historique, préparer scénarios, fixer délai sous 48h si urgent.
PHASE 1 ECOUTE (20 min) :
- Je remarque que vous envisagez peut-être un changement. Je serais déçu de vous perdre.
- Questions clés : Qu'est-ce qui vous ferait rester ? Quelles sont vos aspirations pour les 2 ans ?
PHASE 2 DIAGNOSTIC (10 min) : résumer, valider, identifier le driver principal.
PHASE 3 PROPOSITION (20 min) :
- Scénario 1 : nouvelle mission ou promotion au sein équipe actuelle
- Scénario 2 : mobilité vers autre département ou nouveau rôle
- Délai de réflexion : 3-5 jours minimum
PHASE 4 ENGAGEMENT (5 min) : plan d'action écrit, date suivi dans 7 jours.
ERREURS A EVITER : promesses vagues, pression, ignorance des raisons, absence de suivi.""".strip(),
         "metadata": {"type": "faq_manager", "categorie": "retention", "priorite": "critique"}},

        {"id": "faq_augmenter_engagement", "page_content": """FAQ : Comment augmenter l'engagement d'un employé désengagé ?
Score : engagement < 40 = risque d'absentéisme, turnover, qualité dégradée.
ACTIONS RAPIDES (cette semaine) :
1. Confier mini-projet choisi par l'employé avec autonomie complète
2. Réduire meetings inutiles : supprimer 2-3 réunions hebdo non essentielles
3. Feedback positif régulier : 3 points positifs + 1 amélioration
4. Entretien de clarification : pourquoi le travail intéresse moins ?
ACTIONS STRUCTURELLES (3-6 mois) :
1. Plan de montée en compétence avec objectif mesurable dans 90 jours
2. Clarifier l'utilité : montrer l'impact du travail sur les clients
3. Augmenter l'autonomie : réduire le contrôle, impliquer dans décisions
4. Reconnaître et promouvoir : opportunité de leadership ou mentorat
INDICATEURS : engagement +10 pts à 3 mois = petit succès, +20 pts à 6 mois = succès significatif.""".strip(),
         "metadata": {"type": "faq_manager", "categorie": "engagement", "priorite": "moyenne"}},

        {"id": "faq_gerer_conflit_valeurs", "page_content": """FAQ : Comment gérer quand un employé ne partage pas les valeurs de l'entreprise ?
Situation : fit_organisation < 40, employé se sent exclu ou en conflit de valeurs.
DIAGNOSTIC : valeurs en conflit (éthique, transparence, innovation) ? Temporaire ou structurel ?
ACTIONS COURT TERME (1-2 semaines) :
1. Entretien d'alignement : clarifier valeurs entreprise, écouter les valeurs de l'employé
2. Montrer des exemplaires : projets et collègues qui incarnent la culture
3. Proposer alternative : rôle plus aligné, équipe avec culture proche
ACTIONS MOYEN TERME (1-3 mois) :
1. Programme d'intégration culturelle : mentorat, immersion, formation
2. Écoute structurelle : sondages mensuels d'alignement
DECISION FINALE (après 3 mois) :
- Situation améliorée ? Continuer mentorat.
- Pas d'évolution ? Envisager séparation amiable ou redéploiement interne.
IMPORTANT : forcer quelqu'un à accepter des valeurs contre nature crée de la toxicité.""".strip(),
         "metadata": {"type": "faq_manager", "categorie": "culture", "priorite": "moyenne"}},
    ]

    # ─── 5. CAS REELS ─────────────────────────────────────────────────────────
    docs += [
        {"id": "cas_ingenieur_burnout", "page_content": """CAS REEL 1 : Ingénieur Senior - Burn-out Masqué + Risque Départ
Profil initial : stress=90, engagement=80, satisfaction=60, risque_depart=75, fit_org=65
Contexte : 8 ans entreprise, lead de 3 projets critiques simultanément, sans assistant
Cause : surcharge extrême, reconnaissance insuffisante, travail weekends
Solution : Week 1 entretien urgent + retrait projet. Week 2 promotion lead architect +25% salaire. Month 1 recrutement assistant.
Résultats 3 mois : stress=65 (-25), engagement=85, risque_depart=45 (-30), satisfaction=75 (+15)
ROI : coût action 100k vs coût remplacement 350k.""".strip(),
         "metadata": {"type": "cas_reel", "poste": "ingenieur_senior", "resolution": "positive"}},

        {"id": "cas_ingenieur_junior", "page_content": """CAS REEL 2 : Ingénieur Junior - Désengagement + Manque Mentorat
Profil initial : stress=45, engagement=30, satisfaction=35, risque_depart=60, fit_org=50
Contexte : 1.5 ans entreprise, sans mentor clair, tâches répétitives et ennuyeuses
Cause : manque de feedback, pas de progression visible
Solution : mentor senior dédié 1h/semaine, projet prototype avec autonomie, formation React avancée 20% temps, roadmap 18 mois.
Résultats 3 mois : engagement=50 (+20), satisfaction=55 (+20), risque_depart=45 (-15)
Résultats 12 mois : engagement=70, satisfaction=70, risque_depart=25""".strip(),
         "metadata": {"type": "cas_reel", "poste": "ingenieur_junior", "resolution": "positive"}},

        {"id": "cas_commercial_depart", "page_content": """CAS REEL 3 : Commercial - Départ Suite Crise Reconnaissance
Profil initial : stress=55, engagement=45, satisfaction=30, risque_depart=85, fit_org=60
Contexte : 3 ans, 110% quota, bonus variable réduit sans explication, nouveau manager peu attentif
Cause : absence de reconnaissance, pas de feedback positif
Solution : entretien urgent + explication budget + revalorisation +15% fixe + lead account strategic + plan manager dans 18 mois.
Résultats 3 mois : risque_depart=55 (-30), engagement=60 (+15), satisfaction=55 (+25)
Résultats 12 mois : risque_depart=35, engagement=65, satisfaction=70, promotion effective.""".strip(),
         "metadata": {"type": "cas_reel", "poste": "commercial", "resolution": "positive"}},

        {"id": "cas_manager_burnout", "page_content": """CAS REEL 4 : Manager Tech - Burn-out par Surcharge Managériale
Profil initial : stress=88, engagement=75, satisfaction=55, risque_depart=65, fit_org=70
Contexte : 2 ans manager, 2 équipes 15 personnes, réunions 80% du calendrier
Cause : structure trop flat, trop de reportings, pas de respiration entre réunions
Solution : Week 1 réduction équipe de 15 à 8 (transfert). Week 2 embauche assistant manager. Month 1 formation gestion temps + calendrier protégé 4h focus. Month 2 standups 1x/semaine.
Résultats 3 mois : stress=58 (-30), engagement=85, satisfaction=70, risque_depart=45 (-20)
Résultats 12 mois : stress=50, retention équipe 95% vs 70% avant.""".strip(),
         "metadata": {"type": "cas_reel", "poste": "manager_tech", "resolution": "positive"}},

        {"id": "cas_designer_creativite", "page_content": """CAS REEL 5 : Designer Senior - Perte Créativité
Profil initial : stress=65, engagement=35, satisfaction=40, risque_depart=70, fit_org=50
Contexte : 6 ans designer, autrefois lead design, maintenant trop de tâches répétitives
Cause : pas de mission stimulante, routinisation du poste
Solution : redéfinir rôle (40% leadership, 40% projets stratégiques, 20% routine), embaucher junior pour tâches répétitives, créer design system, lead workshops.
Résultats 3 mois : engagement=55 (+20), satisfaction=60 (+20), risque_depart=45 (-25)
Résultats 12 mois : engagement=75, satisfaction=75, junior team de 3.""".strip(),
         "metadata": {"type": "cas_reel", "poste": "designer", "resolution": "positive"}},

        {"id": "cas_support_burnout_invisible", "page_content": """CAS REEL 6 : Support Client - Burn-out Invisible
Profil initial : stress=75, engagement=80, satisfaction=65, risque_depart=45, fit_org=78
Contexte : 2 ans support, très engagé, volume tickets multiplié par 3 sans recrutement
Attention : risque_depart pas élevé donc peut être ignoré malgré stress critique.
Solution : reconnaissance publique + bonus, recrutement agent support, automatisation FAQ (30% tickets), process de triage clairs.
Résultats 3 mois : stress=60 (-15), satisfaction=75, équipe de 3.
Learning : engagement élevé peut masquer un stress dangereux. Ne pas ignorer stress > 70 même si risque_depart faible.""".strip(),
         "metadata": {"type": "cas_reel", "poste": "support_client", "resolution": "positive"}},

        {"id": "cas_detection_tardive", "page_content": """CAS REEL 7 : Détection Tardive - Employé Part sans Avertissement
Profil apparent : stress=55, engagement=65, satisfaction=70, risque_depart=40 (sous-estimé)
Contexte : 5 ans, bon performer, pas d'indication apparente de problème
Signes manqués : moins présent dans la planification stratégique, mentionné curiosité marché, pas candidaté à opportunité interne.
Résultat : démission surprise, projet critique bloqué 6 semaines, moral équipe impacté.
Solution post-mortem : check-ins mensuels structurels, pulse surveys trimestriels, training manager sur signes subtils.
Learning : risque_depart peut être sous-estimé. Croiser avec signaux comportementaux.""".strip(),
         "metadata": {"type": "cas_reel", "poste": "senior_engineer", "resolution": "negative_learning"}},

        {"id": "cas_retention_trop_tard", "page_content": """CAS REEL 8 : Rétention Tentée Trop Tard
Profil initial : stress=80, engagement=50, satisfaction=25, risque_depart=90
Contexte : 4 ans, dégradation progressive sur 2 ans, nouveau manager en mauvais fit, pas d'augmentation
Situation : employé décide de démissionner, offre externe en main, entretien rétention déclenché en réaction.
Actions prises : promotion + augmentation + nouveau projet.
Résultat : parti quand même, psychologiquement déjà sorti, préavis peu productif.
Learning : rétention fonctionne mieux de manière proactive (score > 65) et non réactive (offre reçue). Les problèmes doivent être adressés AVANT que la décision soit prise.""".strip(),
         "metadata": {"type": "cas_reel", "poste": "various", "resolution": "negative_learning"}},

        {"id": "cas_transformation_equipe", "page_content": """CAS REEL 9 : Transformation Entière Équipe suite Changement Manager
Profil équipe moyen initial : stress=72, engagement=35, satisfaction=40
Contexte : manager autoritaire, turnover 50%/an pendant 2 ans, culture toxique
Cause : style command-control incompatible avec culture d'équipe, objectifs flous, pas de développement.
Solution : transition du manager (coaching inefficace après 6 mois), nouveau manager collaboratif.
Résultats 6 mois : stress=50, engagement=55, satisfaction=65
Résultats 12 mois : stress=45, engagement=70, satisfaction=75, turnover=0%
Learning : parfois un seul changement de manager transforme toute l'équipe.""".strip(),
         "metadata": {"type": "cas_reel", "poste": "equipe_entiere", "resolution": "positive_transformation"}},

        {"id": "cas_profil_exemplaire", "page_content": """CAS REEL 10 : Profil Exemplaire - Développement vers Leadership
Profil initial : stress=15, engagement=85, satisfaction=85, fit_org=90, risque_depart=10
Contexte : 3 ans, excellent contributeur individuel, mentor informel des juniors
Stratégie développement : rôle mentor formel pour 5 juniors, lead design nouvelle plateforme, rotation manager 6 mois, formation leadership trimestrielle.
Résultats 18 mois : promu staff engineer puis engineering manager, leads équipe 15 personnes.
Impact : 8 mentorés promus, plateforme livrée, retention équipe 95%.
Learning : les profils exemplaires sont des multiplicateurs. Investir dans leur croissance = ROI maximum.""".strip(),
         "metadata": {"type": "cas_reel", "poste": "engineer", "resolution": "positive_growth"}},

        {"id": "cas_retour_conge_parental", "page_content": """CAS REEL 11 : Réintégration après Congé Parental
Profil avant congé : stress=40, engagement=75, satisfaction=80, 5 ans ancienneté
Profil au retour : stress=70, engagement=45, satisfaction=50, fit_org=60
Contexte : retour après 6 mois congé parental, équipe réorganisée, manager différent, projets changés.
Support plan : semaine 1 transfert de connaissances uniquement (pas de réunions), semaines 2-4 80% anciens projets 20% nouveaux, mois 2 60-40, mois 3 plein rôle. Buddy peer mentor 2h/semaine. Flexibilité horaire et télétravail.
Résultats 3 mois : stress=55 (-15), engagement=60 (+15), satisfaction=70 (+20)
Résultats 6 mois : stress=40, engagement=75, satisfaction=80, confiance restaurée.
Learning : les retours de congé nécessitent une transition structurée, pas de plongée directe.""".strip(),
         "metadata": {"type": "cas_reel", "poste": "engineer", "resolution": "positive_return"}},

        {"id": "cas_rh_surcharge", "page_content": """CAS REEL 12 : Responsable RH - Surcharge lors de Forte Croissance
Profil initial : stress=82, engagement=70, satisfaction=60, risque_depart=70, fit_org=75
Contexte : 1 RH pour 150 personnes, recrutement +50 personnes par an, processus non matures
Cause : croissance non accompagnée, tout manuel, pas de délégation possible
Solution : mois 1 recrutement HR coordinator, mois 2 automatisation SIRH, mois 3 documentation procédures + délégation, mois 4 formation coordinateur.
Résultats 3 mois : stress=62 (-20), engagement=80, satisfaction=75
Résultats 12 mois : stress=50, équipe RH scalable, qualité services améliorée.""".strip(),
         "metadata": {"type": "cas_reel", "poste": "rh", "resolution": "positive"}},

        {"id": "cas_commercial_fit_faible", "page_content": """CAS REEL 13 : Commercial - Séparation Amiable pour Conflit Éthique
Profil initial : stress=50, engagement=70, satisfaction=75, risque_depart=50, fit_org=20
Contexte : excellent commercial 150% quota, mais modèle de vente agressif incompatible avec ses valeurs éthiques.
Situation : fit_organisation irrécupérable (structure d'entreprise = problème fondamental).
Solution : séparation amiable, aide transition (CV, réseau, interview prep), bonus départ 6 mois salaire, knowledge transfer 4 semaines.
Learning : parfois la séparation amiable est la meilleure solution pour les deux parties. Meilleur qu'un mauvais fit prolongé.""".strip(),
         "metadata": {"type": "cas_reel", "poste": "commercial", "resolution": "separation"}},

        {"id": "cas_manager_conflit_equipe", "page_content": """CAS REEL 14 : Manager - Transition vers Rôle Technique
Profil initial : stress=60, engagement=80, satisfaction=65, fit_org=25
Contexte : nouveau manager (6 mois), style command-control vs équipe culture ouverte, turnover 40%.
Tentative coaching : améliorations lentes après 6 mois.
Solution : transition vers rôle IIC (Principal Engineer), rôle technique sans responsabilité people.
Résultat : manager accepte et soulagement réel, équipe tranquille, nouvelle manager recrutée.
Learning : meilleur contributeur technique ne signifie pas meilleur manager. Le redéploiement peut être gagnant-gagnant.""".strip(),
         "metadata": {"type": "cas_reel", "poste": "manager", "resolution": "transition"}},

        {"id": "cas_ingenieur_depart_faang", "page_content": """CAS REEL 15 : Ingénieur Frontend - Départ Malgré Contre-Offre
Profil initial : stress=70, engagement=75, satisfaction=60, risque_depart=85, fit_org=55
Contexte : 4 ans, expert frontend, offre FAANG reçue +30%, frustré par legacy code.
Actions prises : contre-offre +25% + lead modernisation frontend + liberté tech.
Résultat : parti quand même 6 mois après (ambition tech et culture FAANG trop attractive).
Learning : parfois la rétention est impossible si l'ambition technique dépasse ce que l'entreprise peut offrir. La détection précoce aurait permis une conversation différente plus tôt.""".strip(),
         "metadata": {"type": "cas_reel", "poste": "ingenieur_frontend", "resolution": "negative"}},
    ]

    return docs


docs_part2 = build_documents_part2()
print(f"Part 2 : {len(docs_part2)} documents (FAQ + cas réels)")


def build_documents_part3():
    docs = []

    # ─── 6. RECOMMANDATIONS ───────────────────────────────────────────────────
    docs += [
        {"id": "reco_retention_urgente", "page_content": """Recommandation : risque de départ élevé > 70.
Actions rapides (cette semaine) :
- Planifier entretien de rétention dans les 48h
- Envoyer reconnaissance écrite formelle pour un projet récent réussi
- Identifier les 2 principales raisons du risque de départ
Actions structurelles (3-6 mois) :
- Construire un plan de carrière sur 12 mois avec jalons trimestriels
- Proposer avenant avec nouvelle mission ou promotion dans 60 jours
- Programme de fidélisation : prime rétention, télétravail, formation""".strip(),
         "metadata": {"type": "recommandation", "dimension": "risque_depart", "seuil": "eleve",
                      "short_summary": "Rétention urgente > 70. Entretien 48h, reconnaissance, plan carrière."}},

        {"id": "reco_burnout", "page_content": """Recommandation : burn-out (stress > 85).
Actions rapides (cette semaine) :
- Entretien individuel urgent sous 48h
- Retirer immédiatement 1-2 projets secondaires
- Bloquer 2h vendredi pour débriefer la charge
Actions structurelles (3-6 mois) :
- Audit de charge sur 3 mois
- Redistribuer 30% des tâches récurrentes
- Instaurer point hebdo 15min manager/employé
- Envisager arrêt maladie si nécessaire""".strip(),
         "metadata": {"type": "recommandation", "dimension": "stress", "seuil": "burnout",
                      "short_summary": "Burn-out > 85. Entretien 48h, retirer projets, imposer pause."}},

        {"id": "reco_desengagement", "page_content": """Recommandation : désengagement (engagement < 40).
Actions rapides (cette semaine) :
- Confier un mini-projet transversal choisi par l'employé
- Supprimer 2 réunions hebdo non essentielles
- Entretien individuel pour comprendre les causes
Actions structurelles (3-6 mois) :
- Réaffecter 20% du temps sur une mission à forte valeur ajoutée
- Fixer objectif de montée en compétence mesurable d'ici 90 jours
- Réduire le micro-management, augmenter l'autonomie""".strip(),
         "metadata": {"type": "recommandation", "dimension": "engagement", "seuil": "faible",
                      "short_summary": "Engagement < 40. Mini-projet autonome, réunions moins, feedback."}},

        {"id": "reco_insatisfaction", "page_content": """Recommandation : insatisfaction (satisfaction < 40).
Actions rapides :
- Identifier les 3 principales sources d'insatisfaction
- Améliorer une condition concrète immédiatement (horaires, outils, espace)
Actions structurelles :
- Révision des conditions de travail
- Flexibilité : télétravail, horaires aménagés
- Revalorisation salariale si justifiée""".strip(),
         "metadata": {"type": "recommandation", "dimension": "satisfaction", "seuil": "faible",
                      "short_summary": "Satisfaction < 40. Identifier sources, améliorer conditions, flexibilité."}},

        {"id": "reco_fit_faible", "page_content": """Recommandation : désalignement culturel (fit_organisation < 35).
Actions rapides :
- Entretien d'alignement sur les valeurs communes
- Clarifier les attentes mutuelles
Actions structurelles :
- Ajustement du poste vers une mission plus alignée
- Intégration dans des projets transversaux
- Programme de mentorat avec employé bien intégré
Si pas d'amélioration après 3 mois : envisager séparation amiable ou redéploiement interne.""".strip(),
         "metadata": {"type": "recommandation", "dimension": "fit_organisation", "seuil": "faible",
                      "short_summary": "Fit org < 35. Entretien alignement, clarifier valeurs, ajustement poste."}},

        {"id": "reco_profil_exemplaire", "page_content": """Recommandation : profil exemplaire (stress < 20, engagement > 70, satisfaction > 65).
Actions à prioriser :
- Reconnaissance formelle publique du travail accompli
- Proposition de rôle de mentor pour les juniors
- Plan d'évolution vers leadership dans les 12 mois
- Nouveau challenge à forte valeur ajoutée (projet stratégique)
Risque si inaction : départ vers la concurrence malgré un profil loyal.""".strip(),
         "metadata": {"type": "recommandation", "dimension": "engagement", "seuil": "exemplaire",
                      "short_summary": "Profil exemplaire. Reconnaître, proposer mentor, préparer leadership."}},
    ]

    # ─── 7. COMBINAISONS COMPLEXES ────────────────────────────────────────────
    docs += [
        {"id": "combo_burnout_masque", "page_content": """Profil : burn-out masqué.
Condition : engagement > 70 ET stress > 80.
L'employé est très motivé mais surchargé. Il ne se plaint pas mais s'épuise silencieusement.
Risques : arrêt maladie brutal, départ soudain, effondrement de performance.
Signes : travaille tard régulièrement, refuse ses congés, perfectionnisme excessif.
Actions urgentes : réduire la charge immédiatement même si l'employé refuse, imposer des pauses, suivi RH rapproché bi-mensuel.
Actions structurelles : redistribuer les tâches, fixer des limites claires, valoriser sans surcharger.""".strip(),
         "metadata": {"type": "combinaison", "profil": "burnout_masque", "dimensions": ["engagement", "stress"]}},

        {"id": "combo_depart_cache", "page_content": """Profil : départ caché.
Condition : satisfaction > 70 ET risque_depart > 65.
L'employé semble satisfait mais envisage de partir (opportunité externe probable).
Interprétation : insatisfaction non exprimée ou offre externe attractive reçue.
Actions : entretien de rétention discret, discussion sur les ambitions d'évolution, contre-proposition si possible.""".strip(),
         "metadata": {"type": "combinaison", "profil": "depart_cache", "dimensions": ["satisfaction", "risque_depart"]}},

        {"id": "combo_desalignement_engage", "page_content": """Profil : désalignement culturel malgré engagement.
Condition : fit_organisation < 25 ET engagement > 75.
L'employé est très motivé mais ne se reconnaît pas dans la culture d'entreprise.
Risque : départ vers une entreprise plus alignée avec ses valeurs malgré sa motivation.
Actions : clarifier les valeurs communes, proposer un rôle plus autonome, discuter de l'alignement stratégique.""".strip(),
         "metadata": {"type": "combinaison", "profil": "desalignement_engage", "dimensions": ["fit_organisation", "engagement"]}},

        {"id": "combo_stress_satisfaction", "page_content": """Profil : stress élevé malgré satisfaction.
Condition : satisfaction > 75 ET stress > 75.
L'employé normalise le stress. Burn-out silencieux possible à moyen terme.
Interprétation : peut masquer une normalisation du stress ou difficulté à exprimer son mal-être.
Actions : analyse RH approfondie, ne pas se fier uniquement à la satisfaction déclarée, observer les comportements.""".strip(),
         "metadata": {"type": "combinaison", "profil": "stress_satisfaction", "dimensions": ["satisfaction", "stress"]}},

        {"id": "combo_depart_desengagement", "page_content": """Profil : départ + désengagement simultanés.
Condition : risque_depart > 65 ET engagement < 35.
Situation critique. L'employé est désengagé ET prêt à partir. Double signal d'alarme.
Actions urgentes :
- Entretien de rétention immédiat sous 24-48h
- Proposition concrète d'évolution sous 2 semaines
- Ne pas attendre : chaque jour compte""".strip(),
         "metadata": {"type": "combinaison", "profil": "depart_desengagement", "dimensions": ["risque_depart", "engagement"]}},
    ]

    # ─── 8. ANOMALIES ─────────────────────────────────────────────────────────
    docs += [
        {"id": "anomalie_reponses_extremes_neg", "page_content": """Anomalie : réponses extrêmement négatives (3+ dimensions < 10).
Interprétation possible 1 : biais de réponse négatif (questionnaire rempli sans soin).
Interprétation possible 2 : situation de détresse sévère nécessitant intervention immédiate.
Action : vérifier la sincérité des réponses via entretien individuel, escalader si confirmé.""".strip(),
         "metadata": {"type": "anomalie", "sous_type": "reponses_extremes_neg"}},

        {"id": "anomalie_reponses_extremes_pos", "page_content": """Anomalie : réponses extrêmement positives (3+ dimensions > 90).
Interprétation possible 1 : biais de désirabilité sociale (vouloir paraître bien).
Interprétation possible 2 : questionnaire rempli sans sérieux.
Action : recontacter l'employé pour validation, proposer entretien informel de vérification.""".strip(),
         "metadata": {"type": "anomalie", "sous_type": "reponses_extremes_pos"}},

        {"id": "anomalie_profil_instable", "page_content": """Anomalie : profil très instable (écart > 70 pts entre dimensions).
Interprétation : situation fragmentée, incohérences importantes entre les dimensions.
Exemple : engagement=90, stress=95, satisfaction=20, fit=80 → écart extrême.
Action : analyse RH approfondie, entretien individuel pour comprendre les paradoxes.""".strip(),
         "metadata": {"type": "anomalie", "sous_type": "profil_instable"}},

        {"id": "anomalie_lstm", "page_content": """Anomalie détectée par le modèle LSTM Autoencoder.
Signification : le profil s'écarte significativement des patterns habituels de l'entreprise.
Le modèle IA a détecté une combinaison de scores statistiquement inhabituelle.
Action : attention particulière des RH, investigation manuelle recommandée, entretien de suivi.""".strip(),
         "metadata": {"type": "anomalie", "sous_type": "lstm"}},

        {"id": "anomalie_incoherence_satisfaction_depart", "page_content": """Anomalie : contradiction satisfaction élevée et risque départ élevé.
Condition : satisfaction > 70 ET risque_depart > 65.
Interprétation : insatisfaction cachée non exprimée, ou opportunité externe très attractive.
L'employé peut se sentir satisfait globalement mais avoir une raison précise de partir.
Action : entretien de rétention discret, explorer les ambitions non exprimées.""".strip(),
         "metadata": {"type": "anomalie", "sous_type": "incoherence_sat_depart"}},

        {"id": "anomalie_burnout_engagement", "page_content": """Anomalie : burn-out masqué par engagement.
Condition : engagement > 70 ET stress > 80.
Signal : profil caractéristique du burn-out par surinvestissement.
Risque élevé : arrêt maladie soudain, départ brutal, effondrement sans prévenir.
Action : intervention urgente même si l'employé affirme aller bien, réduire charge immédiatement.""".strip(),
         "metadata": {"type": "anomalie", "sous_type": "burnout_engagement"}},
    ]

    # ─── 9. BONNES PRATIQUES RH ───────────────────────────────────────────────
    docs += [
        {"id": "bp_entretien_retention", "page_content": """Bonne pratique : entretien de rétention.
Quand : risque_depart > 65 ou signal de départ détecté.
Comment : entretien confidentiel, écoute active, pas de jugement, lieu neutre.
Questions clés : Qu'est-ce qui vous ferait rester ? Quelles sont vos aspirations à 2 ans ?
Durée recommandée : 45 à 60 minutes.
Suivi : plan d'action concret envoyé dans les 7 jours suivants.
Impact estimé : risque_depart -15 à -25 pts si entretien réussi et actions concrètes suivies.""".strip(),
         "metadata": {"type": "bonne_pratique", "action": "entretien_retention", "priorite": "critique"}},

        {"id": "bp_feedback_regulier", "page_content": """Bonne pratique : feedback régulier pour améliorer l'engagement.
Fréquence recommandée : hebdomadaire 15 minutes + mensuel 45 minutes.
Format : 3 points positifs + 1 axe d'amélioration + 1 objectif pour la semaine.
Impact mesuré : engagement +10 à +15 pts sur 3 mois en moyenne selon les études.
Erreur commune : feedback uniquement négatif ou uniquement lors des évaluations annuelles.""".strip(),
         "metadata": {"type": "bonne_pratique", "action": "feedback", "priorite": "haute"}},

        {"id": "bp_plan_carriere", "page_content": """Bonne pratique : plan de développement de carrière.
Quand déclencher : engagement < 50 ou risque_depart > 50.
Contenu : objectifs à 6 mois, 1 an, 3 ans + jalons mesurables + formations identifiées + promotions cibles.
Durée construction : 2 entretiens de 1h espacés d'une semaine.
Impact estimé : risque_depart -15 à -20 pts, engagement +10 à +15 pts sur 6 mois.""".strip(),
         "metadata": {"type": "bonne_pratique", "action": "plan_carriere", "priorite": "haute"}},

        {"id": "bp_detection_precoce", "page_content": """Bonne pratique : détection précoce des problèmes.
Outils : pulse surveys mensuels, check-ins bimensuels, observation comportement.
Signes d'alerte précoces : absentéisme croissant, moins de participation, énergie en baisse.
Principe : intervention facile à score 40 pts vs intervention urgente à score 80 pts.
Règle d'or : ne jamais attendre l'évaluation annuelle pour adresser un problème visible.""".strip(),
         "metadata": {"type": "bonne_pratique", "action": "detection_precoce", "priorite": "haute"}},

        {"id": "bp_onboarding_90_jours", "page_content": """Bonne pratique : onboarding structuré sur 90 jours.
Jour 1-30 : accueil, découverte entreprise, équipe, outils, 80% apprentissage.
Jour 31-60 : montée en autonomie, 50% apprentissage 50% production.
Jour 61-90 : autonomie complète, feedback formel, ajustement objectifs.
Buddy dédié : pair mentor pour questions informelles toute la période.
Impact : un bon onboarding réduit de 50% le risque de départ dans les 6 premiers mois.
Signal d'alerte : score engagement < 50 dans les 30 premiers jours = onboarding insuffisant.""".strip(),
         "metadata": {"type": "bonne_pratique", "action": "onboarding", "priorite": "haute"}},

        {"id": "bp_reconnaissance_reguliere", "page_content": """Bonne pratique : reconnaissance régulière.
Types : financière (prime, augmentation) et non financière (félicitations, autonomie, responsabilités).
Fréquence minimum : une reconnaissance formelle par mois par manager.
La reconnaissance non financière a un impact 3x supérieur sur l'engagement selon Gallup.
Formes efficaces : félicitation publique en réunion, email copié à la direction, confier un projet important.
Signal d'alerte : engagement < 40 + satisfaction < 40 = manque de reconnaissance probable.""".strip(),
         "metadata": {"type": "bonne_pratique", "action": "reconnaissance", "priorite": "haute"}},
    ]

    # ─── 10. NIVEAUX DE RISQUE ────────────────────────────────────────────────
    docs += [
        {"id": "niveau_risque_eleve", "page_content": """Niveau de risque ÉLEVÉ dans AiForms.
Conditions déclenchantes automatiques : risque_depart >= 70, stress >= 85, satisfaction <= 15.
Score pondéré > 65 (risque_depart 30%, stress 25%, engagement 20%, satisfaction 15%, fit 10%).
Signification : intervention RH urgente requise sous 48 heures maximum.
Notification automatique : alerte push au manager et au dashboard RH.
Actions requises : entretien individuel, plan d'action écrit, suivi hebdomadaire.""".strip(),
         "metadata": {"type": "niveau_risque", "niveau": "eleve"}},

        {"id": "niveau_risque_moyen", "page_content": """Niveau de risque MOYEN dans AiForms.
Score pondéré entre 35 et 65.
Signification : situation à surveiller, actions préventives recommandées.
Délai d'action recommandé : 2 semaines.
Actions : check-in de suivi, identifier les facteurs de risque, plan préventif léger.""".strip(),
         "metadata": {"type": "niveau_risque", "niveau": "moyen"}},

        {"id": "niveau_risque_faible", "page_content": """Niveau de risque FAIBLE dans AiForms.
Score pondéré < 35.
Signification : employé en bonne situation globale.
Action recommandée : suivi trimestriel standard, maintenir les conditions actuelles.
Opportunité : envisager développement et progression si engagement > 65.""".strip(),
         "metadata": {"type": "niveau_risque", "niveau": "faible"}},
    ]

    # ─── 11. ELIGIBILITE AUTORISATION ────────────────────────────────────────
    docs += [
        {"id": "eligibilite_conge_annuel", "page_content": """Règle d'éligibilité — Congé annuel dans AiForms.
Condition 1 : ancienneté strictement supérieure à 0 mois.
Condition 2 : ancienneté supérieure ou égale à 3 mois pour accès standard.
Condition 3 : solde de congés restant supérieur à 0 jour (refus automatique si solde = 0).
Condition 4 : pas de faute disciplinaire active sur le dossier.
Score IA : si toutes conditions remplies, score > 50% attendu. Solde 0 = score 0.""".strip(),
         "metadata": {"type": "eligibilite", "action": "conge_annuel"}},

        {"id": "eligibilite_teletravail", "page_content": """Règle d'éligibilité — Télétravail dans AiForms.
Condition 1 : performance supérieure ou égale à 2 sur 5 (évaluée par le manager).
Condition 2 : taux d'objectifs supérieur ou égal à 50%.
Condition 3 : pas de faute disciplinaire active.
Condition 4 : ancienneté supérieure ou égale à 6 mois recommandée.
Si performance < 2 : refus automatique, score maximum 35%. Si taux objectifs < 50% : refus automatique.""".strip(),
         "metadata": {"type": "eligibilite", "action": "teletravail"}},

        {"id": "eligibilite_formation", "page_content": """Règle d'éligibilité — Formation dans AiForms.
Condition 1 : ancienneté supérieure ou égale à 3 mois.
Condition 2 : performance supérieure ou égale à 2 sur 5.
Condition 3 : pas de faute disciplinaire active.
Si performance < 2 : refus automatique, score maximum 30%.
La formation est considérée comme un investissement nécessitant un profil stable.""".strip(),
         "metadata": {"type": "eligibilite", "action": "formation"}},

        {"id": "eligibilite_demission", "page_content": """Règle d'éligibilité — Démission dans AiForms.
La démission est un droit absolu, aucune condition d'ancienneté ou de performance requise.
En l'absence de faute disciplinaire : score IA minimum 70%, recommandation accordée.
Workflow automatique déclenché : notification RH + archivage + initiation processus de départ.""".strip(),
         "metadata": {"type": "eligibilite", "action": "demission"}},

        {"id": "eligibilite_reclamation_salaire", "page_content": """Règle d'éligibilité — Réclamation salariale dans AiForms.
Condition 1 : ancienneté supérieure ou égale à 6 mois (strictement).
Condition 2 : pas de faute disciplinaire active.
Si ancienneté < 6 mois : refus automatique, score maximum 30%.
En cas de refus : l'employé peut contacter directement le service RH via la section réclamations.""".strip(),
         "metadata": {"type": "eligibilite", "action": "reclamation_salaire"}},
    ]

    return docs


# ─── ASSEMBLAGE FINAL ────────────────────────────────────────────────────────
all_docs = build_documents() + build_documents_part2() + build_documents_part3()

output_path = "rh_documents.json"
with open(output_path, "w", encoding="utf-8") as f:
    json.dump(all_docs, f, indent=2, ensure_ascii=False)

# Statistiques
from collections import Counter
types = Counter(d["metadata"]["type"] for d in all_docs)
print(f"OK {len(all_docs)} documents RH generes -> {output_path}")
print("\nDistribution :")
for t, n in sorted(types.items()):
    print(f"   - {t:<30} : {n}")
