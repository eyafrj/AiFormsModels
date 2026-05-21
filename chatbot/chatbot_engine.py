import os
import re
from groq import Groq
from pymongo import MongoClient
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

_groq   = Groq(api_key=os.environ.get("GROQ_API_KEY"))
_client = MongoClient(os.environ.get("MONGO_URI"))
_db     = _client[os.environ.get("MONGO_DB", "aiForms")]

# ── DÉTECTER L'INTENTION ──────────────────────────────────────────────────────
def _detecter_intention(question):
    q = question.lower()
    if any(m in q for m in ['risque', 'partir', 'quitter', 'depart', 'départ']):
        return 'risque_depart'
    if any(m in q for m in ['stress', 'burn', 'epuis', 'épuis', 'surcharge']):
        return 'stress'
    if any(m in q for m in ['engag', 'motiv', 'démotiv', 'demotiv']):
        return 'engagement'
    if any(m in q for m in ['satisf', 'content', 'heureux', 'malheureuse']):
        return 'satisfaction'
    if any(m in q for m in ['anomalie', 'signal', 'inhabituel', 'bizarre']):
        return 'anomalies'
    if any(m in q for m in ['département', 'departement', 'equipe', 'équipe', 'service']):
        return 'departement'
    if any(m in q for m in ['contrat', 'cdi', 'cdd', 'stage', 'freelance']):
        return 'contrats'
    if any(m in q for m in ['salaire', 'rémunér', 'remuner', 'paye', 'payé']):
        return 'salaires'
    if any(m in q for m in ['combien', 'nombre', 'total', 'effectif']):
        return 'statistiques'
    if any(m in q for m in ['recommand', 'conseil', 'action', 'faire']):
        return 'recommandations'
    return 'general'

# ── RÉCUPÉRER DONNÉES MONGODB ─────────────────────────────────────────────────
def _get_contexte(intention, question):
    try:
        if intention == 'risque_depart':
            reponses = list(_db.reponses.find(
                {'scores.risque_depart': {'$gte': 65}},
                {'scores': 1, 'employee': 1, 'niveauRisque': 1}
            ).limit(10))
            if not reponses:
                return "Aucun employé à risque de départ détecté."
            lignes = []
            for r in reponses:
                emp = _db.employees.find_one({'_id': r.get('employee')})
                user = _db.users.find_one({'_id': emp['utilisateur']}) if emp else None
                nom = f"{user.get('prenom','')} {user.get('nom','')}" if user else 'Inconnu'
                lignes.append(f"- {nom} : risque_depart={r['scores'].get('risque_depart')}/100, niveau={r.get('niveauRisque')}")
            return "Employés à risque de départ :\n" + '\n'.join(lignes)

        elif intention == 'stress':
            reponses = list(_db.reponses.find(
                {'scores.stress': {'$gte': 70}},
                {'scores': 1, 'employee': 1, 'niveauRisque': 1}
            ).limit(10))
            if not reponses:
                return "Aucun employé avec stress élevé détecté."
            lignes = []
            for r in reponses:
                emp = _db.employees.find_one({'_id': r.get('employee')})
                user = _db.users.find_one({'_id': emp['utilisateur']}) if emp else None
                nom = f"{user.get('prenom','')} {user.get('nom','')}" if user else 'Inconnu'
                lignes.append(f"- {nom} : stress={r['scores'].get('stress')}/100, engagement={r['scores'].get('engagement')}/100")
            return "Employés avec stress élevé :\n" + '\n'.join(lignes)

        elif intention == 'engagement':
            reponses = list(_db.reponses.find(
                {'scores.engagement': {'$lte': 35}},
                {'scores': 1, 'employee': 1}
            ).limit(10))
            if not reponses:
                return "Aucun employé désengagé détecté."
            lignes = []
            for r in reponses:
                emp = _db.employees.find_one({'_id': r.get('employee')})
                user = _db.users.find_one({'_id': emp['utilisateur']}) if emp else None
                nom = f"{user.get('prenom','')} {user.get('nom','')}" if user else 'Inconnu'
                lignes.append(f"- {nom} : engagement={r['scores'].get('engagement')}/100")
            return "Employés désengagés :\n" + '\n'.join(lignes)

        elif intention == 'anomalies':
            reponses = list(_db.reponses.find(
                {'niveauRisque': 'eleve'},
                {'scores': 1, 'employee': 1, 'niveauRisque': 1, 'actionsRapides': 1}
            ).limit(10))
            if not reponses:
                return "Aucune anomalie détectée."
            lignes = []
            for r in reponses:
                emp = _db.employees.find_one({'_id': r.get('employee')})
                user = _db.users.find_one({'_id': emp['utilisateur']}) if emp else None
                nom = f"{user.get('prenom','')} {user.get('nom','')}" if user else 'Inconnu'
                s = r['scores']
                lignes.append(f"- {nom} : engagement={s.get('engagement')}, stress={s.get('stress')}, risque_depart={s.get('risque_depart')}")
            return "Profils à risque élevé (anomalies) :\n" + '\n'.join(lignes)

        elif intention == 'departement':
            resultat = _db.resultatsenquetes.find_one({}, {'parDepartement': 1, 'scoresMoyens': 1})
            if not resultat or not resultat.get('parDepartement'):
                return "Aucune donnée par département disponible."
            lignes = [f"Scores moyens globaux : {resultat.get('scoresMoyens')}"]
            for d in resultat['parDepartement']:
                lignes.append(f"- {d['departement']} ({d['nbRepondants']} employés) : {d['scores']}")
            return '\n'.join(lignes)

        elif intention == 'contrats':
            pipeline = [{'$group': {'_id': '$typeContrat', 'nb': {'$sum': 1}}}]
            result = list(_db.employees.aggregate(pipeline))
            lignes = [f"- {r['_id']} : {r['nb']} employés" for r in result]
            return "Répartition par type de contrat :\n" + '\n'.join(lignes)

        elif intention == 'salaires':
            pipeline = [{'$group': {
                '_id': '$poste',
                'salaire_moyen': {'$avg': '$salaire'},
                'salaire_min':   {'$min': '$salaire'},
                'salaire_max':   {'$max': '$salaire'},
                'nb': {'$sum': 1}
            }}]
            result = list(_db.employees.aggregate(pipeline))
            lignes = [f"- {r['_id']} : moy={round(r['salaire_moyen'])}€, min={r['salaire_min']}€, max={r['salaire_max']}€ ({r['nb']} emp.)" for r in result]
            return "Salaires par poste :\n" + '\n'.join(lignes)

        elif intention == 'statistiques':
            nb_total   = _db.employees.count_documents({})
            nb_eleve   = _db.reponses.count_documents({'niveauRisque': 'eleve'})
            nb_moyen   = _db.reponses.count_documents({'niveauRisque': 'moyen'})
            nb_faible  = _db.reponses.count_documents({'niveauRisque': 'faible'})
            resultat   = _db.resultatsenquetes.find_one({}, {'scoresMoyens': 1})
            scores_moy = resultat.get('scoresMoyens') if resultat else {}
            return (
                f"Statistiques générales :\n"
                f"- Total employés : {nb_total}\n"
                f"- Risque élevé : {nb_eleve}\n"
                f"- Risque moyen : {nb_moyen}\n"
                f"- Risque faible : {nb_faible}\n"
                f"- Scores moyens : {scores_moy}"
            )

        elif intention == 'recommandations':
            reponses = list(_db.reponses.find(
                {'niveauRisque': 'eleve'},
                {'scores': 1, 'employee': 1, 'actionsRapides': 1, 'actionsStructurelles': 1}
            ).limit(5))
            if not reponses:
                return "Aucune recommandation urgente."
            lignes = []
            for r in reponses:
                emp = _db.employees.find_one({'_id': r.get('employee')})
                user = _db.users.find_one({'_id': emp['utilisateur']}) if emp else None
                nom = f"{user.get('prenom','')} {user.get('nom','')}" if user else 'Inconnu'
                lignes.append(f"- {nom} : {', '.join(r.get('actionsRapides', []))}")
            return "Recommandations urgentes :\n" + '\n'.join(lignes)

        else:
            nb_total  = _db.employees.count_documents({})
            resultat  = _db.resultatsenquetes.find_one({}, {'scoresMoyens': 1, 'repartitionRisque': 1})
            scores    = resultat.get('scoresMoyens') if resultat else {}
            repartition = resultat.get('repartitionRisque') if resultat else {}
            return (
                f"Vue générale RH :\n"
                f"- {nb_total} employés\n"
                f"- Scores moyens : {scores}\n"
                f"- Répartition risque : {repartition}"
            )
    except Exception as e:
        print(f"[CHATBOT] erreur MongoDB : {e}")
        return "Données non disponibles."

# ── GÉNÉRER RÉPONSE ───────────────────────────────────────────────────────────
def repondre(question, historique=None):
    intention = _detecter_intention(question)
    contexte  = _get_contexte(intention, question)
    print(f"[CHATBOT] intention={intention}")

    messages = [{'role': 'system', 'content': (
        "Tu es un assistant RH expert pour AiForms. "
        "Tu analyses les données des employés et donnes des conseils RH précis et concrets. "
        "Réponds en français, de façon claire et structurée. "
        "IMPORTANT : Pour stress et risque_depart, score HAUT = mauvais. Pour engagement/satisfaction/fit, score HAUT = bon."
    )}]

    if historique:
        for h in historique[-4:]:
            messages.append({'role': h['role'], 'content': h['content']})

    messages.append({'role': 'user', 'content': (
        f"Contexte données RH :\n{contexte}\n\n"
        f"Question : {question}"
    )})

    try:
        r = _groq.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            max_tokens=500
        )
        return r.choices[0].message.content
    except Exception as e:
        print(f"[CHATBOT] erreur Groq : {e}")
        return "Service temporairement indisponible. Réessayez dans quelques minutes."
