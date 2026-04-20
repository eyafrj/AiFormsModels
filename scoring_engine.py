"""
Scoring Engine
- engagement, satisfaction, stress : scores directs depuis réponses Likert (comme IBM)
- fit_organisation : GradientBoosting
- risque_depart    : GradientBoostingClassifier
"""
import pickle
import json
import numpy as np
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from sklearn.ensemble import IsolationForest

# ── Charger les modèles ───────────────────────────────────────────
analyzer = SentimentIntensityAnalyzer()
modeles  = None
config   = None

try:
    with open('scoring_models.pkl', 'rb') as f:
        modeles = pickle.load(f)
    with open('scoring_config.json', 'r') as f:
        config = json.load(f)
    print("✅ Modèles de scoring IBM chargés")
except Exception as e:
    print(f"⚠️ Modèles scoring non disponibles : {e}")

# ── NLP : Analyse sentiment VADER ────────────────────────────────
def analyser_sentiment(texte):
    if not texte or len(texte.strip()) < 3:
        return 0.0
    return analyzer.polarity_scores(texte)['compound']

# ── Extraction features depuis les réponses ──────────────────────
def extraire_features(reponses, profil_employe=None):
    p = profil_employe or {}

    dims = {
        'engagement': [], 'satisfaction': [], 'stress': [],
        'fit_organisation': [], 'risque_depart': [],
        'management': [], 'conditions_travail': []
    }

    for r in reponses:
        dimension = r.get('dimension', 'engagement')
        type_q    = r.get('type', 'echelle')

        if type_q == 'echelle':
            valeur = float(r.get('valeurEchelle', 3))
            if dimension in dims:
                dims[dimension].append(valeur)

        elif type_q == 'texte_libre':
            texte = r.get('valeurTexte', '')
            if texte:
                sentiment = analyser_sentiment(texte)
                val_equiv = (sentiment + 1) / 2 * 4 + 1
                if dimension in dims:
                    dims[dimension].append(val_equiv)

        elif type_q in ['choix_unique', 'choix_multiple']:
            if dimension in dims:
                dims[dimension].append(3.0)

    def mean_dim(d): return float(np.mean(d)) if d else 3.0

    # Mapper vers colonnes IBM
    job_involvement  = np.clip(mean_dim(dims['engagement']), 1, 4)
    job_satisfaction = np.clip(mean_dim(dims['satisfaction']), 1, 4)
    work_life        = np.clip(5 - mean_dim(dims['stress']), 1, 4)
    env_satisfaction = np.clip(mean_dim(dims['conditions_travail']), 1, 4)
    rel_satisfaction = np.clip(mean_dim(dims['management']), 1, 4)
    overtime_enc     = 1 if mean_dim(dims['stress']) > 3.5 else 0

    anciennete_mois  = p.get('anciennete_mois', 12)
    years_company    = anciennete_mois // 12

    return {
        'Age':                      p.get('age', 35),
        'BusinessTravel_enc':       1,
        'Department_enc':           1,
        'DistanceFromHome':         p.get('distance_home', 5),
        'Education':                p.get('education', 3),
        'EducationField_enc':       0,
        'EnvironmentSatisfaction':  round(env_satisfaction),
        'Gender_enc':               0,
        'JobLevel':                 p.get('job_level', 2),
        'JobRole_enc':              1,
        'MaritalStatus_enc':        1,
        'MonthlyIncome':            p.get('salaire', 5000),
        'NumCompaniesWorked':       p.get('num_companies', 2),
        'OverTime_enc':             overtime_enc,
        'PercentSalaryHike':        p.get('percent_hike', 13),
        'RelationshipSatisfaction': round(rel_satisfaction),
        'StockOptionLevel':         p.get('stock_option', 1),
        'TotalWorkingYears':        years_company,
        'TrainingTimesLastYear':    p.get('training_times', 3),
        'WorkLifeBalance':          round(work_life),
        'YearsAtCompany':           years_company,
        'YearsInCurrentRole':       p.get('years_current_role', 3),
        'YearsSinceLastPromotion':  p.get('years_since_promotion', 2),
        'YearsWithCurrManager':     p.get('years_with_manager', 3),
        # colonnes IBM directes pour risque_depart
        'JobInvolvement':           round(job_involvement),
        'JobSatisfaction':          round(job_satisfaction),
    }

# ── Calcul des 5 scores ───────────────────────────────────────────
def calculer_scores(reponses, profil_employe=None):
    textes_libres = [r for r in reponses if r.get('type') == 'texte_libre' and r.get('valeurTexte')]

    if modeles is None:
        return _fallback_scores(reponses), textes_libres

    features = extraire_features(reponses, profil_employe)

    def clamp(v): return round(max(0.0, min(100.0, float(v))), 1)

    # Scores directs depuis réponses Likert (même logique qu'IBM)
    engagement   = clamp(((features['JobInvolvement'] - 1) / 3) * 100)
    satisfaction = clamp(((features['JobSatisfaction'] - 1) / 3) * 100)
    stress       = clamp(((4 - features['WorkLifeBalance']) / 3) * 100)

    # fit_organisation → GradientBoosting
    features_fit = [features.get(f, 0) for f in config['features_fit']]
    fit = clamp(modeles['fit_organisation'].predict([features_fit])[0])

    # risque_depart → GradientBoostingClassifier → probabilité
    features_risque = [features.get(f, 0) for f in config['features_risque']]
    proba = modeles['risque_depart'].predict_proba([features_risque])[0]
    risque_depart = clamp(proba[1] * 100)

    scores = {
        'engagement':       engagement,
        'satisfaction':     satisfaction,
        'stress':           stress,
        'fit_organisation': fit,
        'risque_depart':    risque_depart
    }

    print(f"📊 Scores : {scores}")
    return scores, textes_libres

# ── Fallback si modèles absents ───────────────────────────────────
def _fallback_scores(reponses):
    dims = {d: [] for d in ['engagement','satisfaction','stress','fit_organisation','risque_depart']}
    for r in reponses:
        d = r.get('dimension', 'engagement')
        if r.get('type') == 'echelle' and d in dims:
            dims[d].append(float(r.get('valeurEchelle', 3)))
    def m(d): return round((np.mean(dims[d]) / 5 * 100) if dims[d] else 50.0, 1)
    return {
        'engagement':       m('engagement'),
        'satisfaction':     m('satisfaction'),
        'stress':           round(100 - m('stress'), 1),
        'fit_organisation': m('fit_organisation'),
        'risque_depart':    round(100 - m('risque_depart'), 1)
    }

# ── Détection anomalies IsolationForest ──────────────────────────
def detecter_anomalies(reponses):
    anomalies = []
    valeurs = [r.get('valeurEchelle', 3) for r in reponses if r.get('type') == 'echelle']

    if not valeurs:
        return anomalies

    if all(v == 5 for v in valeurs):
        anomalies.append('Toutes les réponses sont maximales — possible acquiescement')
    if all(v == 1 for v in valeurs):
        anomalies.append('Toutes les réponses sont minimales — possible rejet systématique')
    if len(valeurs) > 3 and np.std(valeurs) < 0.3:
        anomalies.append('Réponses très uniformes — manque de discrimination')
    if len(valeurs) >= 5:
        X = np.array(valeurs).reshape(-1, 1)
        clf = IsolationForest(contamination=0.1, random_state=42)
        preds = clf.fit_predict(X)
        nb = sum(1 for p in preds if p == -1)
        if nb > 0:
            anomalies.append(f'{nb} réponse(s) inhabituelle(s) détectée(s) par IsolationForest')

    return anomalies

# ── Recommandations ───────────────────────────────────────────────
def generer_recommandations(scores):
    actions_rapides       = []
    actions_structurelles = []

    if scores['engagement'] < 40:
        actions_rapides.append('Organiser un entretien individuel cette semaine')
        actions_structurelles.append('Programme de reconnaissance trimestriel')
    if scores['stress'] > 70:
        actions_rapides.append('Aménagement de charge de travail immédiat')
        actions_structurelles.append('Audit de charge sur 3 mois avec le manager')
    if scores['satisfaction'] < 50:
        actions_rapides.append("Identifier les sources d'insatisfaction en réunion")
        actions_structurelles.append('Révision des conditions de travail et objectifs')
    if scores['fit_organisation'] < 50:
        actions_rapides.append("Partager les valeurs et la vision de l'entreprise")
        actions_structurelles.append("Programme d'alignement culturel sur 6 mois")
    if scores['risque_depart'] > 60:
        actions_rapides.append('Entretien de rétention urgent avec le manager RH')
        actions_structurelles.append('Plan de développement de carrière personnalisé')

    if not actions_rapides:
        actions_rapides.append("Maintenir le niveau d'engagement actuel")
    if not actions_structurelles:
        actions_structurelles.append('Continuer les bonnes pratiques managériales')

    amelioration = min(15, sum([
        5 if scores['engagement'] < 40 else 0,
        4 if scores['stress'] > 70 else 0,
        3 if scores['satisfaction'] < 50 else 0,
        3 if scores['risque_depart'] > 60 else 0
    ]))
    simulation = f"Si ces actions sont appliquées → engagement estimé +{amelioration}% dans 3 mois"

    return actions_rapides[:3], actions_structurelles[:2], simulation

# ── Niveau de risque ──────────────────────────────────────────────
def determiner_niveau_risque(scores):
    score_risque = (
        (100 - scores['engagement']) * 0.3 +
        scores['stress'] * 0.3 +
        scores['risque_depart'] * 0.4
    )
    if score_risque > 65: return 'eleve'
    if score_risque > 40: return 'moyen'
    return 'faible'
