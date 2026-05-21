import re

content = open('scoring_engine.py', encoding='utf-8', errors='replace').read()

# Nouvelle fonction generer_recommandations
nouvelle_fonction = '''def generer_recommandations(scores, profil_employe=None, historique=None):
    eng  = scores['engagement']
    sat  = scores['satisfaction']
    str_ = scores['stress']
    fit  = scores['fit_organisation']
    ris  = scores['risque_depart']

    # Interpreter les scores
    interpretation_eng = 'CRITIQUE' if eng < 40 else 'moyen' if eng < 60 else 'BON'
    interpretation_sat = 'CRITIQUE' if sat < 40 else 'moyen' if sat < 60 else 'BON'
    interpretation_str = 'CRITIQUE burn-out imminent' if str_ > 85 else 'ELEVE surcharge' if str_ > 70 else 'modere' if str_ > 40 else 'BON sain'
    interpretation_fit = 'CRITIQUE' if fit < 40 else 'moyen' if fit < 60 else 'BON'
    interpretation_ris = 'DANGER priorite absolue' if ris > 70 else 'modere' if ris > 40 else 'BON stable'

    # Identifier le probleme principal
    if str_ > 85 and eng < 40:
        probleme = "BURN-OUT IMMINENT : stress critique + desengagement total"
    elif ris > 70:
        probleme = "RISQUE DE DEPART ELEVE : retention prioritaire"
    elif str_ > 70:
        probleme = "SURCHARGE : stress eleve a traiter"
    elif eng < 40:
        probleme = "DESENGAGEMENT : motivation a restaurer"
    elif fit < 40:
        probleme = "MAUVAIS FIT : alignement a ameliorer"
    else:
        probleme = "PROFIL POSITIF : maintien et evolution"

    # Contexte profil
    profil_txt = ""
    if profil_employe:
        profil_txt = f"""
Profil :
- Poste      : {profil_employe.get('poste', 'N/A')}
- Contrat    : {profil_employe.get('typeContrat', 'CDI')}
- Anciennete : {profil_employe.get('anciennete_mois', 0)} mois
- Performance: {profil_employe.get('performance', 3)}/5"""

    # Historique
    historique_txt = ""
    if historique and len(historique) > 0:
        historique_txt = "\\nEvolution :"
        for h in historique[-3:]:
            s = h.get('scores', {})
            historique_txt += f"\\n- {h.get('date','N/A')} : eng={s.get('engagement',0):.0f} sat={s.get('satisfaction',0):.0f} stress={s.get('stress',0):.0f} risque={s.get('risque_depart',0):.0f}"
        if len(historique) >= 2:
            ancien = historique[-2].get('scores', {})
            tendances = []
            if eng - ancien.get('engagement', eng) < -10: tendances.append(f"engagement en baisse")
            if str_ - ancien.get('stress', str_) > 10:    tendances.append(f"stress en hausse")
            if ris - ancien.get('risque_depart', ris) > 10: tendances.append(f"risque depart en hausse")
            if tendances: historique_txt += f"\\nTendances : {', '.join(tendances)}"

    prompt = f"""Tu es un expert RH senior.

Scores de l employe :
Score          | Valeur    | Interpretation
---------------|-----------|---------------
Engagement     | {eng:.0f}/100   | {interpretation_eng}
Satisfaction   | {sat:.0f}/100   | {interpretation_sat}
Stress         | {str_:.0f}/100   | {interpretation_str}
Fit org        | {fit:.0f}/100   | {interpretation_fit}
Risque depart  | {ris:.0f}/100   | {interpretation_ris}

PROBLEME PRINCIPAL : {probleme}
{profil_txt}
{historique_txt}

REGLES STRICTES :
- Si BURN-OUT : repos + reduction charge + action individuelle. PAS de reunion equipe.
- Si RISQUE DEPART : plan retention + carriere + reconnaissance. PAS parler de stress si stress < 70.
- Si PROFIL POSITIF : evolution + promotion + mentorat. PAS inventer de problemes. PAS de sport.
- Baser les recommandations UNIQUEMENT sur le PROBLEME PRINCIPAL.
- Ne pas mentionner un probleme si son interpretation est BON ou modere.
- Chaque action commence par un VERBE concret (Organiser, Proposer, Reduire, Mettre en place).

Genere en francais :
1. Actions rapides (2 actions RH concretes cette semaine)
2. Actions structurelles (2 actions RH long terme 3-6 mois)
3. Simulation : score engagement passera de {eng:.0f} a [valeur] dans 3 mois

Sois direct et professionnel."""

    try:
        import ollama
        response = ollama.chat(model='mistral', messages=[{'role': 'user', 'content': prompt}])
        texte    = response['message']['content']

        lignes                = [l.strip() for l in texte.split('\\n') if l.strip()]
        actions_rapides       = []
        actions_structurelles = []
        simulation            = ''
        section               = None

        for ligne in lignes:
            ll = ligne.lower()
            if 'action' in ll and 'rapide' in ll:                section = 'rapide'
            elif 'action' in ll and ('structur' in ll or 'long' in ll): section = 'structurelle'
            elif 'simulation' in ll or 'impact' in ll or '3.' in ll:   section = 'simulation'
            elif ligne[0] in '-*' or (len(ligne) > 2 and ligne[0].isdigit() and ligne[1] in '.)'):
                contenu = ligne.lstrip('-*0123456789.) ').strip()
                if   contenu and section == 'rapide'       and len(actions_rapides) < 2:       actions_rapides.append(contenu)
                elif contenu and section == 'structurelle' and len(actions_structurelles) < 2: actions_structurelles.append(contenu)
                elif contenu and section == 'simulation'   and not simulation:                 simulation = contenu

        if not actions_rapides:       actions_rapides       = [texte[:300]]
        if not actions_structurelles: actions_structurelles = [texte[300:500] if len(texte) > 300 else texte]
        if not simulation:
            am = min(15, sum([5 if eng<40 else 0, 4 if str_>70 else 0, 3 if sat<50 else 0, 3 if ris>60 else 0]))
            simulation = f"Engagement estime +{am}% dans 3 mois (base : {eng:.0f}/100)"

        return actions_rapides[:2], actions_structurelles[:2], simulation

    except Exception as e:
        print(f"Mistral non disponible : {e}")
        return _fallback(scores)

'''

# Remplacer la fonction dans le fichier
pattern = r'def generer_recommandations\(scores.*?(?=def _fallback)'
result  = re.sub(pattern, nouvelle_fonction, content, flags=re.DOTALL)

if result != content:
    open('scoring_engine.py', 'w', encoding='utf-8').write(result)
    print("OK - fonction remplacee")
else:
    print("ERREUR - pattern non trouve")
