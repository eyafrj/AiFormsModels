"""

╔══════════════════════════════════════════════════════════════════╗
║         AiForms – Chatbot RH Intelligent  (version finale v3)   ║
╚══════════════════════════════════════════════════════════════════╝

"""

import os
from groq import Groq
from pymongo import MongoClient
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

_groq   = Groq(api_key=os.environ["GROQ_API_KEY"])
_client = MongoClient(os.environ["MONGO_URI"])
_db     = _client[os.environ.get("MONGO_DB", "aiForms")]

# ── RAG ───────────────────────────────────────────────────────────────────
try:
    from chatbot.rag_engine import get_contexte_rag, init_rag
    _rag_disponible = init_rag()
except Exception as e:
    print(f"[RAG] Non disponible : {e}")
    _rag_disponible = False
    def get_contexte_rag(*a, **kw): return ""


# ══════════════════════════════════════════════════════════════════
# 1. UTILITAIRES
# ══════════════════════════════════════════════════════════════════

def _get_nom(employee_id) -> str:
    try:
        emp = _db.employees.find_one({'_id': employee_id})
        if not emp:
            return "Inconnu"
        user = _db.users.find_one({'_id': emp.get('utilisateur')})
        if not user:
            return "Inconnu"
        return f"{user.get('prenom', '')} {user.get('nom', '')}".strip() or "Inconnu"
    except Exception:
        return "Inconnu"


def _now() -> str:
    return datetime.now().strftime("%d/%m/%Y %H:%M")


def _valide(nom: str) -> bool:
    """Filtre les entrées orphelines."""
    return nom != "Inconnu"


# ══════════════════════════════════════════════════════════════════
# 2. SMART CONTEXT SWITCHING
# ══════════════════════════════════════════════════════════════════

ROLE_PROFILES = {
    "manager": {
        "prompt": (
            "Tu as accès complet : dashboard global, rapports, tous les employés, "
            "toutes les statistiques et tous les workflows."
        ),
        "tone": "précis et directif",
        "allowed": ["*"],
    },
    "rh": {
        "prompt": (
            "Tu es spécialisé RH analytics : tendances, recommandations, gestion des talents, "
            "suivi d'engagement et plans d'action."
        ),
        "tone": "analytique et bienveillant",
        "allowed": [
            "risque_depart", "stress", "engagement", "satisfaction",
            "satisfaction_elevee", "satisfaction_moyenne",
            "anomalies", "departement", "contrats", "salaires",
            "statistiques", "recommandations", "rapport", "performance",
            "notification", "general",
        ],
    },
    "employe": {
        "prompt": (
            "Tu réponds uniquement sur les demandes personnelles, le statut des formulaires "
            "et les règles qui s'appliquent à l'employé. "
            "Tu n'as PAS accès aux données des autres employés."
        ),
        "tone": "simple et rassurant",
        "allowed": [
            "demande", "statut", "regles", "documentation",
            "navigation", "suggestion", "general", "eligibilite",
        ],
    },
    "default": {
        "prompt": "Tu es un assistant RH généraliste pour AiForms.",
        "tone": "neutre et professionnel",
        "allowed": ["general", "documentation"],
    },
}

def _role_profile(role: str) -> dict:
    return ROLE_PROFILES.get(role, ROLE_PROFILES["default"])


# ══════════════════════════════════════════════════════════════════
# 3. DÉTECTION D'INTENTION (enrichie)
# ══════════════════════════════════════════════════════════════════

INTENTIONS = {
    'risque_depart':       ['risque', 'partir', 'quitter', 'depart', 'départ'],
    'stress':              ['stress', 'burn', 'epuis', 'épuis', 'surcharge'],
    'engagement':          ['engag', 'motiv', 'démotiv', 'demotiv'],
    'satisfaction_elevee': ['satisfaction elev', 'satisfaction haut', 'satisfait',
                            'tres content', 'très content', 'satisfaction bon',
                            'bonne satisfaction'],
    'satisfaction_moyenne':['satisfaction moy', 'satisfaction normal', 'satisfaction moyen'],
    'satisfaction':        ['satisf', 'content', 'heureux', 'malheureuse', 'insatisf',
                            'satisfaction faible', 'satisfaction basse'],
    'anomalies':           ['anomalie', 'signal', 'inhabituel', 'bizarre'],
    'departement':         ['département', 'departement', 'equipe', 'équipe', 'service'],
    'contrats':            ['contrat', 'cdi', 'cdd', 'stage', 'freelance'],
    'salaires':            ['salaire', 'rémunér', 'remuner', 'paye', 'payé'],
    'statistiques':        ['combien', 'nombre', 'total', 'effectif'],
    'recommandations':     ['recommand', 'conseil', 'faire'],
    'performance':         ['performance', 'scores employe', 'chaque employe',
                            'chaque employé', 'tous les employe', 'individuel',
                            'par employe', 'par employé'],
    'navigation':          ['ouvre', 'affiche', 'montre', 'va sur', 'accède',
                            'dashboard', 'page', 'section', 'navigue', 'ouvrir'],
    # ── Éligibilité IA (priorité haute pour employe) ─────────────
    'eligibilite':         ['puis-je', 'est-ce que je peux', 'ai-je droit', 'suis-je éligible',
                            'éligible', 'eligible', 'puis je', 'je peux avoir',
                            'avoir un congé', 'avoir le droit', 'peut-on', 'accordé',
                            'sera accepté', 'sera refusé', 'mes chances'],
    'demande':             ['demande', 'autorisation', 'congé', 'conge',
                            'formulaire', 'soumettre', 'créer demande'],
    'statut':              ['statut', 'état', 'etat', 'en attente',
                            'validé', 'approuvé', 'rejet'],
    'regles':              ['règle', 'regle', 'pourquoi refus', 'refusée', 'refus',
                            'comprend', 'comprendre', 'critère', 'condition',
                            'quota', 'délai', 'éligib', 'ancienneté requise'],
    'documentation':       ['comment', 'aide', 'tutoriel', 'guide',
                            'apprendre', 'utiliser', 'fonctionne',
                            'enquête', 'enquete', 'répondre', 'repondre',
                            'score', 'calcul', 'vérifier'],
    'rapport':             ['rapport', 'report', 'génère', 'genere', 'résumé',
                            'resume', 'synthèse', 'export', 'bilan'],
    'suggestion':          ['suggestion', 'propose', 'que puis-je', 'que faire',
                            'option', 'aide moi', 'quoi faire'],
    'notification':        ['alerte', 'notif', 'urgent', 'pending',
                            'deadline', 'échéance'],
    'workflow':            ['workflow', 'processus', 'automatise',
                            'créer et notifier', 'valider et'],
    'suivi':               ['qui sont', 'qui est', 'lesquels', 'leurs noms',
                            'donne les noms', 'liste les', 'montre les',
                            'détail', 'detail', 'plus d info', 'plus info'],
    'rapport_pdf':         ['pdf', 'exporter', 'télécharger', 'download',
                            'export pdf', 'genere pdf', 'génère pdf'],
}

def _detecter_intention(question: str) -> str:
    q = question.lower()
    # Priorité haute pour eligibilite (avant demande)
    for m in INTENTIONS['eligibilite']:
        if m in q:
            return 'eligibilite'
    for intention, mots in INTENTIONS.items():
        if intention == 'eligibilite': continue
        if any(m in q for m in mots):
            return intention
    return 'general'


# ══════════════════════════════════════════════════════════════════
# 3b. ÉLIGIBILITÉ IA — Analyse du profil réel de l'employé
# ══════════════════════════════════════════════════════════════════

def _detecter_type_demande(question: str) -> str:
    q = question.lower()
    if any(m in q for m in ['congé', 'conge', 'vacance', 'repos', 'annuel']): return 'conge_annuel'
    if any(m in q for m in ['télétravail', 'teletravail', 'distance', 'remote']):  return 'teletravail'
    if any(m in q for m in ['formation', 'stage', 'apprentissage', 'cours']):   return 'formation'
    if any(m in q for m in ['démission', 'demission', 'quitter', 'partir']):    return 'demission'
    if any(m in q for m in ['réclamation', 'reclamation', 'salaire', 'augment']): return 'reclamation_salaire'
    return None


def _analyser_eligibilite(user_id: str, question: str) -> str:
    """Lit le profil réel de l'employé depuis MongoDB et applique la logique métier."""
    try:
        from bson import ObjectId
        uid = ObjectId(user_id) if user_id else None

        # Charger employé
        emp = _db.employees.find_one({'utilisateur': uid}) if uid else None
        if not emp:
            return (
                "⚠️ Je n'ai pas trouvé votre profil employé en base.\n"
                "Contactez votre administrateur RH."
            )

        # Calcul ancienneté
        date_debut = emp.get('dateDebutPoste')
        anciennete = 0
        if date_debut:
            from datetime import datetime
            delta = datetime.now() - date_debut.replace(tzinfo=None) if date_debut.tzinfo else datetime.now() - date_debut
            anciennete = int(delta.days / 30)

        type_contrat  = emp.get('typeContrat', 'CDI')
        performance   = emp.get('performance')
        taux_obj      = emp.get('tauxObjectifs')

        # Absences et retards depuis congés
        absences = list(_db.conges.find({'employeeId': emp['_id'], 'type': 'absence'}))
        retards  = list(_db.conges.find({'employeeId': emp['_id'], 'type': 'retard'}))
        nb_abs   = len(absences)
        nb_ret   = len(retards)

        # Solde congés
        solde_doc = _db.soldconges.find_one({'employee': emp['_id']}) if 'soldconges' in _db.list_collection_names() else None
        if solde_doc:
            solde = solde_doc.get('solde', 0)
        else:
            annee_s = datetime.now().year
            conges_pris_s = list(_db.conges.find({
                'employeeId': emp['_id'],
                'type':       'conge_paye',
                'statut':     {'$in': ['Accepté', 'Accepte', 'accepte', 'accepté']},
                'dateDebut':  {'$gte': datetime(annee_s, 1, 1)}
            }))
            jours_pris_s = sum(c.get('dureeJours', 0) for c in conges_pris_s)
            solde = max(0, 18 - jours_pris_s)

        # Faute disciplinaire
        faute = emp.get('fauteDisciplinaire', False)

        # Détecter le type de demande
        type_demande = _detecter_type_demande(question)

        # ── Construire le profil réel ───────────────────────────────────
        profil_txt = (
            f"📄 **Votre profil actuel :**\n"
            f"  • Ancienneté : **{anciennete} mois**\n"
            f"  • Contrat    : **{type_contrat}**\n"
            f"  • Performance: **{performance}/5** {chr(9989) if performance and performance >= 3 else chr(9888)+chr(65039) if performance else '(non évalué)'}\n"
            f"  • Absences   : **{nb_abs}** | Retards : **{nb_ret}**\n"
            f"  • Solde congés: **{solde} jours**\n"
            f"  • Faute disc.: **{'Oui ⚠️' if faute else 'Non ✅'}**\n\n"
        )

        if not type_demande:
            return profil_txt + "❓ Précisez le type de demande : congé, télétravail, formation, démission, réclamation salaire."

        # ── Appel modèle ML (Random Forest) ───────────────────────
        from chatbot.workflow_engine import _predict_ml
        payload_ml = {
            "anciennete_mois":     anciennete,
            "type_contrat":        type_contrat,
            "nb_absences":         nb_abs,
            "nb_retards":          nb_ret,
            "jours_absence":       nb_abs,
            "solde_conges":        solde,
            "performance":         performance if performance else 3,
            "taux_objectifs":      taux_obj if taux_obj else 90,
            "heures_sup":          False,
            "faute_disciplinaire": faute,
            "nb_reclamations_actives": 0,
            "niveau_poste":        2,
            "action":              type_demande,
        }
        ml = _predict_ml(payload_ml)

        labels = {
            'conge_annuel':       'Congé annuel',
            'teletravail':        'Télétravail',
            'formation':          'Formation',
            'demission':          'Démission',
            'reclamation_salaire':'Réclamation salaire'
        }
        label  = labels.get(type_demande, type_demande)
        score  = ml.get('scoreIA', 0)
        accord = ml.get('autorisation') == 1
        proba  = ml.get('probabilite', {})

        proba_txt = f"(score IA : **{score}%** | accordée : {proba.get('accordee', 0)}% / refusée : {proba.get('refusee', 0)}%)"

        if accord:
            extra = f"\n  • Il vous reste **{solde} jour(s)** de congés disponibles." if type_demande == 'conge_annuel' else ""
            return (
                profil_txt +
                f"✅ **{label} : probablement ACCORDÉe** {proba_txt}{extra}\n\n"
                f"💡 Vous pouvez soumettre votre demande via **Demande IA** dans votre dashboard."
            )
        else:
            raison_solde = ""
            if type_demande == 'conge_annuel':
                if solde == 0:
                    raison_solde = "\n  • ⚠️ Solde de congés épuisé : **0 jour** restant. Vous ne pouvez pas poser de congé."
                else:
                    raison_solde = f"\n  • ℹ️ Solde de congés actuel : **{solde} jour(s)**. Vous pouvez demander au maximum **{solde} jour(s)**."
            return (
                profil_txt +
                f"🚫 **{label} : probablement REFUSÉe** {proba_txt}{raison_solde}\n\n"
                f"💡 Pour être éligible, vérifiez votre ancienneté, performance et solde de congés."
            )

    except Exception as e:
        print(f'[ELIGIBILITE] erreur : {e}')
        return "Impossible de vérifier votre éligibilité pour le moment. Contactez votre RH."


# ══════════════════════════════════════════════════════════════════
# 4. NATURAL LANGUAGE → API MAPPING
# ══════════════════════════════════════════════════════════════════

API_ROUTES = {
    'risque_depart':       'GET /employees?risk=high',
    'stress':              'GET /employees?stress=high',
    'engagement':          'GET /employees?engagement=low',
    'satisfaction':        'GET /employees?satisfaction=low',
    'satisfaction_elevee': 'GET /employees?satisfaction=high',
    'satisfaction_moyenne':'GET /employees?satisfaction=medium',
    'anomalies':           'GET /employees?niveauRisque=eleve',
    'departement':         'GET /analytics/departments',
    'contrats':            'GET /employees/contracts/summary',
    'salaires':            'GET /employees/salary/summary',
    'statistiques':        'GET /analytics/stats',
    'recommandations':     'GET /analytics/recommendations',
    'performance':         'GET /reports/generate?type=performance',
    'rapport':             'GET /reports/generate?type=rh',
    'demande':             'POST /requests/new',
    'statut':              'GET /requests?status=pending',
    'notification':        'GET /notifications?priority=high',
}

def _get_api_hint(intention: str) -> str:
    route = API_ROUTES.get(intention)
    return f"\n[API] → `{route}`" if route else ""


# ══════════════════════════════════════════════════════════════════
# 5. RULE EXPLAINER ENGINE (sans IA)
# ══════════════════════════════════════════════════════════════════

REGLES_METIER = {
    "quota": {
        "label": "Quota atteint",
        "description": "Le nombre maximum de demandes autorisées pour cette période a été atteint.",
        "solution": "Attendez le début de la prochaine période ou contactez votre RH.",
    },
    "délai": {
        "label": "Délai non respecté",
        "description": "La demande doit être soumise au moins 48h avant la date souhaitée.",
        "solution": "Soumettez votre demande plus tôt la prochaine fois.",
    },
    "éligibilité": {
        "label": "Profil non éligible",
        "description": "Votre type de contrat ou ancienneté ne permet pas cette demande.",
        "solution": "Vérifiez les conditions d'éligibilité dans le guide RH.",
    },
    "document": {
        "label": "Document manquant",
        "description": "Un ou plusieurs justificatifs requis n'ont pas été joints.",
        "solution": "Ajoutez les pièces justificatives et resoumettez la demande.",
    },
    "approbation": {
        "label": "Approbation hiérarchique manquante",
        "description": "Votre manager direct n'a pas encore validé la demande.",
        "solution": "Relancez votre manager ou contactez le service RH.",
    },
}

def _expliquer_regles(question: str) -> str:
    q = question.lower()
    raisons = []
    mapping = {
        "quota":       ["quota", "limite", "maximum", "dépasse"],
        "délai":       ["délai", "delai", "trop tard", "48h", "date"],
        "éligibilité": ["éligib", "eligib", "contrat", "ancienneté", "profil"],
        "document":    ["document", "pièce", "justif", "fichier"],
        "approbation": ["approbation", "manager", "hiérarchie", "valida"],
    }
    for cle, mots in mapping.items():
        if any(m in q for m in mots):
            raisons.append(cle)
    if not raisons:
        raisons = list(REGLES_METIER.keys())

    lignes = ["**Explication du refus — Règles système :**\n"]
    for cle in raisons:
        r = REGLES_METIER[cle]
        lignes.append(
            f"❌ **{r['label']}**\n"
            f"   → {r['description']}\n"
            f"   💡 {r['solution']}\n"
        )
    return "\n".join(lignes)


# ══════════════════════════════════════════════════════════════════
# 6. AUTO-SUGGESTION DE COMMANDES
# ══════════════════════════════════════════════════════════════════

SUGGESTIONS_PAR_ROLE = {
    "manager": [
        "📊 Voir les statistiques globales",
        "⚠️  Afficher les employés à risque élevé",
        "📈 Analyser l'engagement par département",
        "📋 Générer un rapport RH mensuel",
        "🔔 Voir les alertes urgentes",
        "📑 Rapport de performance de chaque employé",
        "😰 Qui est en stress élevé ?",
        "💔 Qui a une satisfaction faible ?",
    ],
    "rh": [
        "👥 Qui est à risque de départ ?",
        "😰 Employés avec stress élevé",
        "💼 Répartition des contrats",
        "💡 Recommandations urgentes",
        "📊 Analyse par département",
        "📑 Rapport de performance individuel",
        "💔 Employés avec satisfaction faible",
        "😊 Employés avec satisfaction élevée",
    ],
    "employe": [
        "📝 Créer une nouvelle demande",
        "🔍 Voir mes demandes en attente",
        "❓ Pourquoi ma demande a été refusée ?",
        "📖 Comment utiliser AiForms ?",
        "✅ Vérifier mon éligibilité",
    ],
    "default": [
        "📊 Vue générale RH",
        "📖 Guide d'utilisation",
        "📝 Soumettre une demande",
    ],
}

def _get_suggestions(role: str) -> str:
    suggestions = SUGGESTIONS_PAR_ROLE.get(role, SUGGESTIONS_PAR_ROLE["default"])
    lignes = ["**Suggestions de commandes :**"] + [f"  • {s}" for s in suggestions]
    return "\n".join(lignes)


# ══════════════════════════════════════════════════════════════════
# 7. SMART DOCUMENTATION ASSISTANT
# ══════════════════════════════════════════════════════════════════

DOC_BASE = {
    "créer une demande": {
        "titre": "📝 Comment créer une demande d'autorisation ?",
        "etapes": [
            "1. Connectez-vous et accédez à votre **Dashboard**.",
            "2. Cliquez sur **Demande IA** dans le menu ou les actions rapides.",
            "3. Sélectionnez le **type de demande** : congé, télétravail, formation, démission, réclamation salaire.",
            "4. Le système récupère automatiquement votre **profil** (ancienneté, contrat, performance, absences).",
            "5. L'**IA analyse** votre demande et génère un score de 0 à 100.",
            "6. Vous recevez une **décision immédiate** : Accordée ou Refusée avec les raisons.",
            "7. Consultez vos demandes dans l'onglet **Autorisations IA** de votre dashboard.",
        ],
        "conseil": "💡 L'IA applique des règles métier : ancienneté minimum 3 mois, pas de faute disciplinaire, solde congés suffisant.",
        "roles": ["employe", "rh", "manager"],
    },
    "dashboard": {
        "titre": "📊 Comprendre les Dashboards AiForms",
        "etapes": [
            "1. **Dashboard Admin** : vue globale avec onglets Dashboard / Enquêtes RH.",
            "2. **Dashboard Manager** : 5 onglets — Accueil, Congés, Absences & Retards, Autorisations IA, Évaluations, Enquêtes RH.",
            "3. **Dashboard Employé** : vos demandes, statuts, résultats d'enquêtes personnels.",
            "4. Section **Enquêtes RH** (admin/manager) : voir les réponses par employé avec scores IA détaillés.",
            "5. Bouton **Recalculer IA** : recalcule les scores d'une réponse si Flask était inaccessible lors de la soumission.",
            "6. Section **Évaluations** (manager) : saisir la performance (1-5) et le taux d'objectifs (%) de chaque employé.",
        ],
        "conseil": "💡 Les scores sont calculés par CamemBERT + Likert direct selon la dimension. Stress et risque_depart : score bas = mauvais.",
        "roles": ["manager", "rh", "admin"],
    },
    "enquête": {
        "titre": "📋 Comment créer et gérer une enquête RH ?",
        "etapes": [
            "1. Accédez au **Form Builder** depuis le menu admin.",
            "2. Choisissez un **template prédéfini** : Engagement, Satisfaction, Stress & Bien-être, Risque de Départ, Management, Complète 5D.",
            "3. **Glissez-déposez** les types de questions : échelle Likert, choix unique/multiple, texte libre, Oui/Non.",
            "4. Pour chaque question, assignez la **dimension RH** : engagement, satisfaction, stress, fit_organisation, risque_depart.",
            "5. Configurez le **ciblage** : tous les employés, département, type de contrat, ancienneté, génération.",
            "6. **Publiez** l'enquête — elle devient visible pour les employés ciblés.",
            "7. Les résultats sont analysés par **CamemBERT + Likert** et des recommandations LLM sont générées automatiquement.",
        ],
        "conseil": "💡 Pour les questions Stress et Risque de départ : formuler dans le sens positif (1=mauvais, 5=bon). Ex: 'J'envisage de rester (1=partir, 5=rester)'.",
        "roles": ["admin", "manager", "rh"],
    },
    "scores": {
        "titre": "🤖 Comment sont calculés les scores IA ?",
        "etapes": [
            "1. **Engagement, Satisfaction, Fit** : calculés par CamemBERT RH (modèle NLP français fine-tuné).",
            "2. **Stress et Risque de départ** : calculés directement par conversion Likert (1→0/100, 5→100/100) — plus fiable que CamemBERT.",
            "3. **Affichage inversé** : stress et risque_depart sont inversés à l'affichage — score affiché haut = mauvais.",
            "4. **Niveau de risque** : calculé par pondération (risque_depart 30%, stress 25%, engagement 20%, satisfaction 15%, fit 10%).",
            "5. Seuils : ÉLEVÉ > 65, MOYEN 40-65, FAIBLE < 25.",
            "6. **Recommandations** : générées par le LLM Llama 3.3 (Groq) basées sur les scores réels mesurés uniquement.",
        ],
        "conseil": "💡 Seules les dimensions ayant des questions dans l'enquête sont calculées. Les autres ne sont pas affichées.",
        "roles": ["admin", "manager", "rh", "employe"],
    },
    "autorisations": {
        "titre": "🤖 Comment fonctionne l'autorisation par IA ?",
        "etapes": [
            "1. L'employé ou manager soumet une demande via le formulaire **Autorisation IA**.",
            "2. Le backend Node.js envoie les données au **modèle ML** (Random Forest, précision 98%) via Flask.",
            "3. Le modèle calcule un **score IA** (0-100) et une recommandation : Accorder ou Refuser.",
            "4. Des **règles métier** peuvent overrider le modèle : ancienneté < 3 mois → refus, faute disciplinaire → refus, solde congés = 0 → refus.",
            "5. La décision est affichée instantanément avec le score et les recommandations.",
            "6. En cas de refus, l'employé peut soumettre une **réclamation**.",
        ],
        "conseil": "💡 Types supportés : conge_annuel, teletravail, formation, demission, reclamation_salaire, autorisation_speciale.",
        "roles": ["employe", "rh", "manager"],
    },
    "chatbot": {
        "titre": "💬 Comment utiliser le Chatbot RH ?",
        "etapes": [
            "1. Le chatbot est accessible depuis toutes les pages via l'icône en bas à droite.",
            "2. Il détecte automatiquement votre **rôle** (admin, manager, employé) et adapte ses réponses.",
            "3. Posez des questions en langage naturel : 'Qui est stressé ?', 'Générer un rapport', 'Pourquoi mon refus ?'.",
            "4. Il accède en **temps réel** à vos données MongoDB : scores, niveaux de risque, recommandations.",
            "5. Supporte les **workflows** : 'Créer et notifier', 'Analyser et générer rapport'.",
            "6. Peut **générer des PDFs** de rapports RH à télécharger.",
        ],
        "conseil": "💡 Tapez 'Quelles sont mes options ?' pour voir les commandes disponibles selon votre rôle.",
        "roles": ["employe", "rh", "manager", "admin"],
    },
}

def _get_doc_contexte(question: str, role: str) -> str:
    q = question.lower()
    mapping = {
        "créer une demande": ['demande', 'autorisation', 'soumettre', 'formulaire', 'conge', 'congé'],
        "dashboard":         ['dashboard', 'tableau de bord', 'accueil', 'évaluation', 'evaluation'],
        "enquête":           ['enquête', 'enquete', 'form builder', 'formulaire rh', 'questionnaire', 'template'],
        "scores":            ['score', 'calcul', 'camembert', 'likert', 'niveau de risque', 'ia analyse'],
        "autorisations":     ['autorisation', 'refus', 'ia décision', 'modèle ml', 'règle', 'eligib'],
        "chatbot":           ['chatbot', 'assistant', 'comment utiliser', 'commande', 'option'],
    }
    for cle, mots in mapping.items():
        if any(m in q for m in mots):
            doc = DOC_BASE.get(cle)
            if doc and (role in doc['roles'] or role == 'manager'):
                return (
                    f"{doc['titre']}\n\n"
                    + "\n".join(doc['etapes'])
                    + f"\n\n{doc['conseil']}"
                )
    return (
        "📚 **Documentation AiForms disponible :**\n"
        "• Créer une demande d'autorisation IA\n"
        "• Utiliser les dashboards (admin, manager, employé)\n"
        "• Créer et gérer des enquêtes RH (Form Builder)\n"
        "• Comprendre les scores IA (CamemBERT, Likert, niveau de risque)\n"
        "• Fonctionnement de l'autorisation par IA\n"
        "• Utiliser le Chatbot RH\n\n"
        "Posez votre question précise pour un guide pas-à-pas."
    )


# ══════════════════════════════════════════════════════════════════
# 8. NAVIGATION INTELLIGENTE
# ══════════════════════════════════════════════════════════════════

NAV_ROUTES = {
    'manager': {
        'dashboard':      {'url': '/manager/dashboard',                    'label': '📊 Dashboard Manager'},
        'risque':         {'url': '/manager/dashboard?filter=risk_high',   'label': '⚠️  Dashboard – Risque élevé'},
        'engagement':     {'url': '/manager/dashboard?filter=low_engagement', 'label': '📉 Dashboard – Faible engagement'},
        'stress':         {'url': '/manager/dashboard?filter=stress_high', 'label': '😰 Dashboard – Stress élevé'},
        'demandes':       {'url': '/manager/dashboard',                    'label': '📝 Mes demandes'},
        'analytics':      {'url': '/manager/dashboard',                    'label': '📈 Analytics'},
        'rapport':        {'url': '/manager/dashboard',                    'label': '📋 Rapports RH'},
        'notifications':  {'url': '/manager/dashboard',                    'label': '🔔 Notifications'},
        'autorisations':  {'url': '/manager/autorisation',                 'label': '🤖 Autorisations IA'},
        'autorisation':   {'url': '/manager/autorisation',                 'label': '🤖 Autorisations IA'},
        'reclamations':   {'url': '/manager/reclamations',                 'label': '📋 Réclamations'},
        'reclamation':    {'url': '/manager/reclamations',                 'label': '📋 Réclamations'},
    },
    'rh': {
        'dashboard':      {'url': '/dashboard',                            'label': '📊 Dashboard RH'},
        'risque':         {'url': '/dashboard?filter=risk_high',           'label': '⚠️  Dashboard – Risque élevé'},
        'engagement':     {'url': '/dashboard?filter=low_engagement',      'label': '📉 Dashboard – Faible engagement'},
        'stress':         {'url': '/dashboard?filter=stress_high',         'label': '😰 Dashboard – Stress élevé'},
        'analytics':      {'url': '/dashboard',                            'label': '📈 Analytics'},
        'rapport':        {'url': '/dashboard',                            'label': '📋 Rapports RH'},
        'notifications':  {'url': '/dashboard',                            'label': '🔔 Notifications'},
        'employes':       {'url': '/dashboard',                            'label': '👥 Employés'},
        'autorisations':  {'url': '/app/autorisations',                    'label': '🤖 Autorisations IA'},
    },
    'employe': {
        'dashboard':      {'url': '/employee/dashboard',                   'label': '📊 Mon Dashboard'},
        'demandes':       {'url': '/employee/autorisation',                'label': '📝 Mes demandes'},
        'enquetes':       {'url': '/employee/enquetes',                    'label': '📋 Enquêtes'},
        'reclamation':    {'url': '/employee/reclamation',                 'label': '📩 Réclamations'},
        'autorisations':  {'url': '/employee/autorisation',                'label': '🤖 Mes autorisations'},
        'autorisation':   {'url': '/employee/autorisation',                'label': '🤖 Mes autorisations'},
    },
    'default': {
        'dashboard':    {'url': '/dashboard',                            'label': '📊 Dashboard'},
    }
}

def _get_nav_action(question: str, role: str = 'default') -> str:
    q       = question.lower()
    routes  = NAV_ROUTES.get(role, NAV_ROUTES['default'])
    for cle, nav in routes.items():
        if cle in q:
            return (
                f"🧭 **Navigation** → {nav['label']}\n"
                f"   Lien : `{nav['url']}`\n"
                f"   *(Le système va ouvrir cette page automatiquement)*"
            )
    return ""


# ══════════════════════════════════════════════════════════════════
# 9. SMART NOTIFICATION MANAGER
# ══════════════════════════════════════════════════════════════════

def _get_notifications() -> str:
    """Retourne les alertes ET les noms des employés concernés."""
    try:
        collections = _db.list_collection_names()

        # Employés à risque élevé
        docs_risque = list(_db.reponses.find(
            {'niveauRisque': 'eleve'},
            {'employee': 1, 'scores': 1}
        ))
        noms_risque = [_get_nom(r.get('employee')) for r in docs_risque]
        noms_risque = [n for n in noms_risque if _valide(n)]

        nb_attente = _db.demandes.count_documents(
            {'statut': 'en_attente'}
        ) if 'demandes' in collections else 0

        nb_deadline = _db.demandes.count_documents({
            'dateEcheance': {'$lte': datetime.now()},
            'statut': {'$ne': 'validé'}
        }) if 'demandes' in collections else 0

        alertes = []
        if noms_risque:
            alertes.append(
                f"🔴 **{len(noms_risque)} employé(s) en risque élevé** :\n"
                + "\n".join(f"   • {n}" for n in noms_risque)
            )
        if nb_attente > 0:
            alertes.append(f"⏳ **{nb_attente} demande(s)** en attente de traitement")
        if nb_deadline > 0:
            alertes.append(f"⚠️  **{nb_deadline} demande(s)** avec deadline dépassée")

        if not alertes:
            return "✅ Aucune alerte urgente en ce moment."
        return "**Alertes actives :**\n\n" + "\n\n".join(alertes)

    except Exception as e:
        print(f"[NOTIF] erreur : {e}")
        return "Notifications indisponibles."


# ══════════════════════════════════════════════════════════════════
# 10. SMART REPORTING ASSISTANT
# ══════════════════════════════════════════════════════════════════

def _generer_rapport() -> str:
    try:
        nb_total  = _db.employees.count_documents({})
        nb_eleve  = _db.reponses.count_documents({'niveauRisque': 'eleve'})
        nb_moyen  = _db.reponses.count_documents({'niveauRisque': 'moyen'})
        nb_faible = _db.reponses.count_documents({'niveauRisque': 'faible'})

        # Calcul des scores moyens directement depuis reponses si resultatsenquetes vide
        res    = _db.resultatsenquetes.find_one({}, {'scoresMoyens': 1})
        scores = res.get('scoresMoyens', {}) if res else {}

        if not scores:
            # Fallback : calculer depuis reponses
            pipeline = [{'$group': {
                '_id': None,
                'engagement':    {'$avg': '$scores.engagement'},
                'stress':        {'$avg': '$scores.stress'},
                'satisfaction':  {'$avg': '$scores.satisfaction'},
                'risque_depart': {'$avg': '$scores.risque_depart'},
            }}]
            result = list(_db.reponses.aggregate(pipeline))
            if result:
                r = result[0]
                scores = {
                    'engagement':    round(r.get('engagement', 0), 1),
                    'stress':        round(r.get('stress', 0), 1),
                    'satisfaction':  round(r.get('satisfaction', 0), 1),
                    'risque_depart': round(r.get('risque_depart', 0), 1),
                }

        top_risque = list(_db.reponses.find(
            {'niveauRisque': 'eleve'},
            {'scores': 1, 'employee': 1, 'actionsRapides': 1}
        ).limit(3))
        top_lignes = [
            f"  • {_get_nom(r.get('employee'))} — "
            f"actions : {', '.join(r.get('actionsRapides', ['À définir']))}"
            for r in top_risque
            if _valide(_get_nom(r.get('employee')))
        ]

        return (
            f"📋 **Rapport RH — AiForms** | {_now()}\n"
            f"{'─'*45}\n"
            f"👥 **Effectif total** : {nb_total} employés\n\n"
            f"📊 **Scores moyens** :\n"
            f"  • Engagement     : {scores.get('engagement', 'N/A')}/100\n"
            f"  • Stress         : {scores.get('stress', 'N/A')}/100\n"
            f"  • Risque départ  : {scores.get('risque_depart', 'N/A')}/100\n"
            f"  • Satisfaction   : {scores.get('satisfaction', 'N/A')}/100\n\n"
            f"⚠️  **Répartition des risques** :\n"
            f"  • Élevé  : {nb_eleve}\n"
            f"  • Moyen  : {nb_moyen}\n"
            f"  • Faible : {nb_faible}\n\n"
            f"🚨 **Priorités d'action** :\n"
            + "\n".join(top_lignes or ["  Aucune priorité urgente."])
        )
    except Exception as e:
        print(f"[RAPPORT] erreur : {e}")
        return "Rapport indisponible."


# ══════════════════════════════════════════════════════════════════
# 11. RÉCUPÉRATION DONNÉES MONGODB
# ══════════════════════════════════════════════════════════════════

def _get_contexte(intention: str) -> str:
    try:
        if intention == 'risque_depart':
            docs = list(_db.reponses.find(
                {'scores.risque_depart': {'$gte': 60}},
                {'scores': 1, 'employee': 1, 'niveauRisque': 1}
            ).limit(15))
            if not docs:
                return "Aucun employé à risque de départ détecté."
            lignes = [
                f"- {_get_nom(r.get('employee'))} : "
                f"risque_depart={r['scores'].get('risque_depart')}/100, "
                f"niveau={r.get('niveauRisque')}"
                for r in docs if _valide(_get_nom(r.get('employee')))
            ]
            return ("Aucun employé identifiable à risque." if not lignes
                    else "Employés à risque de départ :\n" + "\n".join(lignes))

        elif intention == 'stress':
            docs = list(_db.reponses.find(
                {'scores.stress': {'$gte': 60}},
                {'scores': 1, 'employee': 1}
            ).limit(15))
            if not docs:
                return "✅ Aucun employé avec stress élevé (≥ 60/100) détecté."
            lignes = [
                f"- {_get_nom(r.get('employee'))} : "
                f"stress={r['scores'].get('stress')}/100, "
                f"engagement={r['scores'].get('engagement')}/100"
                for r in docs if _valide(_get_nom(r.get('employee')))
            ]
            return ("Données stress disponibles mais employés non identifiables." if not lignes
                    else "Employés avec stress élevé :\n" + "\n".join(lignes))

        elif intention == 'engagement':
            docs = list(_db.reponses.find(
                {'scores.engagement': {'$lte': 40}},
                {'scores': 1, 'employee': 1}
            ).limit(15))
            if not docs:
                return "✅ Aucun employé désengagé détecté."
            lignes = [
                f"- {_get_nom(r.get('employee'))} : "
                f"engagement={r['scores'].get('engagement')}/100"
                for r in docs if _valide(_get_nom(r.get('employee')))
            ]
            return ("Aucun employé identifiable désengagé." if not lignes
                    else "Employés désengagés :\n" + "\n".join(lignes))

        elif intention == 'satisfaction':
            docs = list(_db.reponses.find(
                {'scores.satisfaction': {'$lte': 40}},
                {'scores': 1, 'employee': 1}
            ).limit(15))
            if not docs:
                return "✅ Aucun employé avec satisfaction faible détecté."
            lignes = [
                f"- {_get_nom(r.get('employee'))} : "
                f"satisfaction={r['scores'].get('satisfaction')}/100"
                for r in docs if _valide(_get_nom(r.get('employee')))
            ]
            return ("Données disponibles mais employés non identifiables." if not lignes
                    else "Employés avec satisfaction faible (≤ 40/100) :\n" + "\n".join(lignes))

        elif intention == 'satisfaction_elevee':
            docs = list(_db.reponses.find(
                {'scores.satisfaction': {'$gte': 70}},
                {'scores': 1, 'employee': 1}
            ).limit(15))
            if not docs:
                return "Aucun employé avec satisfaction élevée (≥ 70/100) détecté."
            lignes = [
                f"- {_get_nom(r.get('employee'))} : "
                f"satisfaction={r['scores'].get('satisfaction')}/100"
                for r in docs if _valide(_get_nom(r.get('employee')))
            ]
            return ("Données disponibles mais employés non identifiables." if not lignes
                    else "Employés avec satisfaction élevée (≥ 70/100) :\n" + "\n".join(lignes))

        elif intention == 'satisfaction_moyenne':
            docs = list(_db.reponses.find(
                {'scores.satisfaction': {'$gt': 40, '$lt': 70}},
                {'scores': 1, 'employee': 1}
            ).limit(15))
            if not docs:
                return "Aucun employé avec satisfaction moyenne (41–69/100) détecté."
            lignes = [
                f"- {_get_nom(r.get('employee'))} : "
                f"satisfaction={r['scores'].get('satisfaction')}/100"
                for r in docs if _valide(_get_nom(r.get('employee')))
            ]
            return ("Données disponibles mais employés non identifiables." if not lignes
                    else "Employés avec satisfaction moyenne (41–69/100) :\n" + "\n".join(lignes))

        elif intention == 'anomalies':
            docs = list(_db.reponses.find(
                {'niveauRisque': 'eleve'},
                {'scores': 1, 'employee': 1}
            ).limit(15))
            if not docs:
                return "Aucune anomalie détectée."
            lignes = [
                f"- {_get_nom(r.get('employee'))} : "
                f"engagement={r['scores'].get('engagement')}, "
                f"stress={r['scores'].get('stress')}, "
                f"risque_depart={r['scores'].get('risque_depart')}"
                for r in docs if _valide(_get_nom(r.get('employee')))
            ]
            return ("Aucun profil identifiable." if not lignes
                    else "Profils à risque élevé :\n" + "\n".join(lignes))

        elif intention == 'departement':
            res = _db.resultatsenquetes.find_one({}, {'parDepartement': 1, 'scoresMoyens': 1})
            if not res or not res.get('parDepartement'):
                return "Aucune donnée par département disponible."
            lignes = [f"Scores moyens globaux : {res.get('scoresMoyens')}"]
            for d in res['parDepartement']:
                lignes.append(
                    f"- {d['departement']} ({d['nbRepondants']} employés) : {d['scores']}"
                )
            return "\n".join(lignes)

        elif intention == 'contrats':
            result = list(_db.employees.aggregate([
                {'$group': {'_id': '$typeContrat', 'nb': {'$sum': 1}}}
            ]))
            lignes = [f"- {r['_id']} : {r['nb']} employés" for r in result]
            return "Répartition par type de contrat :\n" + "\n".join(lignes)

        elif intention == 'salaires':
            result = list(_db.employees.aggregate([
                {'$group': {
                    '_id': '$poste',
                    'moy': {'$avg': '$salaire'},
                    'min': {'$min': '$salaire'},
                    'max': {'$max': '$salaire'},
                    'nb':  {'$sum': 1}
                }}
            ]))
            lignes = [
                f"- {r['_id']} : moy={round(r['moy'])}€, "
                f"min={r['min']}€, max={r['max']}€ ({r['nb']} emp.)"
                for r in result
            ]
            return "Salaires par poste :\n" + "\n".join(lignes)

        elif intention == 'statistiques':
            nb_total  = _db.employees.count_documents({})
            nb_eleve  = _db.reponses.count_documents({'niveauRisque': 'eleve'})
            nb_moyen  = _db.reponses.count_documents({'niveauRisque': 'moyen'})
            nb_faible = _db.reponses.count_documents({'niveauRisque': 'faible'})
            pipeline = [{'$group': {
                '_id': None,
                'eng': {'$avg': '$scores.engagement'},
                'str': {'$avg': '$scores.stress'},
                'sat': {'$avg': '$scores.satisfaction'},
                'rsk': {'$avg': '$scores.risque_depart'},
            }}]
            agg = list(_db.reponses.aggregate(pipeline))
            sc  = agg[0] if agg else {}
            return (
                f"Statistiques générales :\n"
                f"- Total employés   : {nb_total}\n"
                f"- Risque élevé     : {nb_eleve}\n"
                f"- Risque moyen     : {nb_moyen}\n"
                f"- Risque faible    : {nb_faible}\n"
                f"- Engagement moy   : {round(sc.get('eng', 0), 1)}/100\n"
                f"- Stress moy       : {round(sc.get('str', 0), 1)}/100\n"
                f"- Satisfaction moy : {round(sc.get('sat', 0), 1)}/100\n"
                f"- Risque départ moy: {round(sc.get('rsk', 0), 1)}/100"
            )

        elif intention == 'recommandations':
            docs = list(_db.reponses.find(
                {'niveauRisque': 'eleve'},
                {'scores': 1, 'employee': 1, 'actionsRapides': 1}
            ).limit(5))
            if not docs:
                return "Aucune recommandation urgente."
            lignes = [
                f"- {_get_nom(r.get('employee'))} : "
                f"{', '.join(r.get('actionsRapides', ['Action à définir']))}"
                for r in docs if _valide(_get_nom(r.get('employee')))
            ]
            return ("Aucun profil identifiable." if not lignes
                    else "Recommandations urgentes :\n" + "\n".join(lignes))

        elif intention == 'performance':
            docs = list(_db.reponses.find(
                {},
                {'scores': 1, 'employee': 1, 'niveauRisque': 1}
            ).limit(20))
            if not docs:
                return "Aucune donnée de performance disponible."
            lignes = [
                f"- {_get_nom(r.get('employee'))} : "
                f"engagement={r['scores'].get('engagement')}/100, "
                f"stress={r['scores'].get('stress')}/100, "
                f"satisfaction={r['scores'].get('satisfaction')}/100, "
                f"risque_depart={r['scores'].get('risque_depart')}/100, "
                f"niveau={r.get('niveauRisque')}"
                for r in docs if _valide(_get_nom(r.get('employee')))
            ]
            return ("Aucun profil identifiable." if not lignes
                    else "Rapport de performance individuel :\n" + "\n".join(lignes))

        elif intention == 'suivi':
            docs = list(_db.reponses.find(
                {'niveauRisque': 'eleve'},
                {'scores': 1, 'employee': 1, 'actionsRapides': 1}
            ).limit(10))
            if not docs:
                return "Aucun employé en risque élevé actuellement."
            lignes = [
                f"- {_get_nom(r.get('employee'))} : "
                f"stress={r['scores'].get('stress')}/100, "
                f"risque_depart={r['scores'].get('risque_depart')}/100, "
                f"engagement={r['scores'].get('engagement')}/100"
                for r in docs if _valide(_get_nom(r.get('employee')))
            ]
            return ("Aucun profil identifiable." if not lignes
                    else "Détail des employés en risque élevé :\n" + "\n".join(lignes))

        else:  # general
            nb_total = _db.employees.count_documents({})
            pipeline = [{'$group': {
                '_id': None,
                'eng': {'$avg': '$scores.engagement'},
                'str': {'$avg': '$scores.stress'},
                'sat': {'$avg': '$scores.satisfaction'},
                'rsk': {'$avg': '$scores.risque_depart'},
            }}]
            agg = list(_db.reponses.aggregate(pipeline))
            sc  = agg[0] if agg else {}
            nb_eleve  = _db.reponses.count_documents({'niveauRisque': 'eleve'})
            nb_moyen  = _db.reponses.count_documents({'niveauRisque': 'moyen'})
            nb_faible = _db.reponses.count_documents({'niveauRisque': 'faible'})
            return (
                f"Vue générale RH :\n"
                f"- {nb_total} employés\n"
                f"- Engagement moy   : {round(sc.get('eng', 0), 1)}/100\n"
                f"- Stress moy       : {round(sc.get('str', 0), 1)}/100\n"
                f"- Satisfaction moy : {round(sc.get('sat', 0), 1)}/100\n"
                f"- Risque départ moy: {round(sc.get('rsk', 0), 1)}/100\n"
                f"- Risque élevé     : {nb_eleve}\n"
                f"- Risque moyen     : {nb_moyen}\n"
                f"- Risque faible    : {nb_faible}"
            )

    except Exception as e:
        print(f"[CHATBOT] erreur MongoDB : {e}")
        return "Données temporairement indisponibles."


# ══════════════════════════════════════════════════════════════════
# 12. POINT D'ENTRÉE PRINCIPAL
# ══════════════════════════════════════════════════════════════════

def repondre(question: str, historique: list = None, role: str = "default", user_id: str = None) -> str:

    # ── Sanitize ────────────────────────────────────────────
    mots_interdits = ['doc_base', 'nav_routes', '_get_', 'import ', 'exec(', 'eval(']
    if any(m in question.lower() for m in mots_interdits):
        return "⚠️ Commande non reconnue.\n\n" + _get_suggestions(role)

    # ── Filtre questions hors-sujet RH ──────────────────────────────
    mots_rh = [
        'employ', 'stress', 'engag', 'satisf', 'risque', 'cong', 'salaire',
        'absent', 'performance', 'manager', 'equipe', 'équipe', 'formation',
        'télétravail', 'teletravail', 'demission', 'démission', 'contrat',
        'score', 'enquete', 'enquête', 'rapport', 'dashboard', 'notif',
        'burn', 'depart', 'départ', 'retention', 'rétention', 'aiformes',
        'rh', 'ressource', 'humain', 'anomalie', 'feedback', 'carrière',
        'carrierre', 'poste', 'anciennet', 'reclamation', 'réclamation',
        'autorisation', 'workflow', 'alerte', 'niveau', 'dimension', 'fit',
        'motivation', 'qui est', 'qui sont', 'combien', 'statistique',
        'recommendation', 'recommand', 'plan', 'action', 'que faire',
    ]
    if not any(m in question.lower() for m in mots_rh):
        return (
            "🤖 Je suis un assistant RH spécialisé pour **AiForms**.\n"
            "Je réponds uniquement aux questions liées aux ressources humaines.\n\n"
            + _get_suggestions(role)
        )

    intention = _detecter_intention(question)
    profil    = _role_profile(role)
    print(f"[CHATBOT] intention={intention} | rôle={role} | {_now()}")

    # ── Vérification d'accès par rôle ────────────────────────────
    allowed = profil["allowed"]
    if "*" not in allowed and intention not in allowed:
        return (
            f"🔒 Accès restreint : votre rôle **{role}** ne permet pas d'accéder "
            f"à cette information.\nContactez votre administrateur si nécessaire."
        )

    # ── Bloquer demande IA pour manager ────────────────────────────
    if role == 'manager' and intention in ('demande', 'eligibilite', 'regles', 'statut'):
        return (
            "🔒 La fonctionnalité **Demande IA** est réservée aux **employés** uniquement.\n"
            "En tant que manager, votre rôle est de gérer et traiter les demandes de votre équipe.\n\n"
            "Vous pouvez :\n"
            "  • 📋 Consulter les réclamations → **Réclamations** dans le menu\n"
            "  • 📅 Valider les congés → **Gestion Congés**\n"
            "  • ⭐ Évaluer vos employés → **Évaluations**\n"
            "  • 📊 Analyser les enquêtes RH → **Enquêtes RH**"
        )

    # ── Rediriger manager vers réclamations ──────────────────────────
    if role == 'manager' and any(m in question.lower() for m in ['réclamation', 'reclamation']):
        return (
            "🧧 **Navigation** → 📋 Gestion des Réclamations\n"
            "   Lien : `/manager/reclamations`\n"
            "   *(Le système va ouvrir cette page automatiquement)*"
        )

    # ── Cas directs sans IA ───────────────────────────────────────
    if intention == 'suggestion':
        return _get_suggestions(role)

    if intention == 'navigation':
        nav = _get_nav_action(question, role)
        if nav:
            return nav
        # Si nav vide mais intention navigation → chercher avec le LLM
        # Pour les routes connues, retourner directement le lien dashboard par défaut
        routes = NAV_ROUTES.get(role, NAV_ROUTES['default'])
        default_nav = routes.get('dashboard')
        if default_nav:
            return (
                f"🧭 **Navigation** → {default_nav['label']}\n"
                f"   Lien : `{default_nav['url']}`\n"
                f"   *(Le système va ouvrir cette page automatiquement)*"
            )

    if intention == 'regles':
        return _expliquer_regles(question)

    if intention == 'notification':
        return _get_notifications()

    if intention == 'eligibilite':
        return _analyser_eligibilite(user_id, question)

    # ── FIX 1 : rapport_pdf retourne une string, pas un dict ──────
    if intention == 'rapport_pdf':
        return "📄 Utilisez les boutons PDF dans l'interface pour télécharger vos rapports."

    # ── Contexte MongoDB ──────────────────────────────────────────
    if role == 'employe' and intention in ('demande', 'statut', 'general'):
        contexte = _get_doc_contexte(question, role)
    elif intention == 'rapport':
        contexte = _generer_rapport()
    elif intention == 'documentation':
        contexte = _get_doc_contexte(question, role)
    else:
        contexte = _get_contexte(intention)

    # ── Enrichissement RAG ───────────────────────────────────────
    rag_contexte = get_contexte_rag(question, k=3)

    api_hint = '' if role == 'employe' else _get_api_hint(intention)

    # ── Prompt système ────────────────────────────────────────────
    system_prompt = (
        "Tu es un assistant RH expert pour AiForms. "
        f"Adapte ton langage : {profil['tone']}. "
        "Réponds en français, de façon claire et structurée. "
        "IMPORTANT : stress et risque_depart élevé = mauvais. "
        "engagement/satisfaction élevé = bon. "
        "Propose toujours une action concrète à la fin.\n\n"
        "⚠️ RÈGLE ABSOLUE : N'invente JAMAIS de noms, scores ou données RH. "
        "Utilise UNIQUEMENT les données du contexte fourni. "
        "Si une donnée est absente, dis-le explicitement.\n\n"
        "📚 UTILISATION DU CONTEXTE RAG :\n"
        "- Si le CONTEXTE RAG contient un benchmark, une étude ou un plan d'action pertinent, "
        "CITE-LE explicitement avec sa source (ex: 'Selon Gallup 2023...', 'D'après l'ANI 2008...'). \n"
        "- Pour les questions sur 'c'est bien ou mal ?', compare TOUJOURS avec le benchmark RAG.\n"
        "- Pour les questions 'que faire ?', utilise le plan d'action RAG correspondant au seuil exact.\n"
        "- Pour les questions d'un employé sur un refus, cite la règle exacte du guide RAG.\n"
        "- Ne répète pas les données brutes MongoDB sans les enrichir avec le contexte RAG.\n\n"
        f"Contexte rôle : {profil['prompt']}"
    )

    messages = [{'role': 'system', 'content': system_prompt}]

    # ── FIX 2 : sécuriser l'historique — content peut être un dict ─
    if historique:
        for h in historique[-6:]:
            contenu = h.get('content', '')
            if isinstance(contenu, dict):
                contenu = str(contenu)
            if contenu:
                messages.append({'role': h['role'], 'content': contenu})

    rag_section = f"\n\n{rag_contexte}" if rag_contexte else ""
    messages.append({'role': 'user', 'content': (
        f"{rag_section}\n\n"
        f"Données RH en temps réel (MongoDB) :\n{contexte}\n"
        f"{api_hint}\n\n"
        f"Question : {question}"
    )})

    # ── Appel Groq ────────────────────────────────────────────────
    try:
        r = _groq.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            max_tokens=700,
        )
        reponse = r.choices[0].message.content

        if len(reponse) < 200 and intention == 'general':
            reponse += f"\n\n{_get_suggestions(role)}"

        return reponse

    except Exception as e:
        print(f"[CHATBOT] erreur Groq : {e}")
        return "Service temporairement indisponible. Réessayez dans quelques minutes."


# ══════════════════════════════════════════════════════════════════
# 13. USAGE DIRECT
# ══════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    historique = []
    exemples = [
        ("Voir les alertes urgentes",                      "rh"),
        ("qui sont ??",                                    "rh"),
        ("rapport de performance de chaque employé",       "manager"),
        ("qui a une satisfaction élevée ?",                "rh"),
        ("qui a une satisfaction moyenne ?",               "rh"),
        ("qui est à risque de stress ?",                   "rh"),
        ("Génère un rapport RH",                           "manager"),
        ("Pourquoi ma demande est refusée ?",              "employe"),
        ("Quelles sont mes options ?",                     "employe"),
    ]
    for question, role in exemples:
        print(f"\n{'═'*60}\n[{role.upper()}] {question}\n{'─'*60}")
        rep = repondre(question, historique, role)
        print(rep)
        historique.append({'role': 'user',      'content': question})
        historique.append({'role': 'assistant', 'content': rep})