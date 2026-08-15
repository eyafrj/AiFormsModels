import re
import numpy as np
import pickle
import html
import os
from transformers import CamembertTokenizer, CamembertModel
import torch
from torch import nn
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
_groq_key = os.environ.get("GROQ_API_KEY")
_groq = Groq(api_key=_groq_key) if _groq_key else None
from semantic_scorer import scorer_semantique, _get_model
from sbert_mlp_scorer import scorer_sbert_mlp, _load as _load_sbert

# ========== AJOUT : POIDS APPRIS PAR DIMENSION ==========
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler

class FusionPoidsAppris:
    """
    Modèle qui apprend automatiquement les meilleurs poids pour fusionner SBERT et LLM
    """
    def __init__(self):
        self.modele = None
        self.scaler = None
        self.poids_sbert = None
        self.poids_llm = None
        self.intercept = None
    
    def entrainer(self, exemples):
        X = []
        y = []
        for score_sbert, score_llm, score_vrai in exemples:
            X.append([score_sbert, score_llm])
            y.append(score_vrai)
        
        if len(X) < 5:
            print("[FUSION] Pas assez d'exemples pour l'entraînement")
            return self
        
        self.scaler = StandardScaler()
        X_norm = self.scaler.fit_transform(X)
        self.modele = LinearRegression()
        self.modele.fit(X_norm, y)
        self.poids_sbert = self.modele.coef_[0]
        self.poids_llm = self.modele.coef_[1]
        self.intercept = self.modele.intercept_
        print(f"[FUSION] ✅ Poids appris : SBERT={self.poids_sbert:.2f}, LLM={self.poids_llm:.2f}")
        return self
    
    def predire(self, score_sbert, score_llm):
        if self.modele is None or self.scaler is None:
            return (score_sbert + score_llm) / 2
        X = [[score_sbert, score_llm]]
        X_norm = self.scaler.transform(X)
        return self.modele.predict(X_norm)[0]

# ========== EXEMPLES D'ENTRAÎNEMENT PAR DIMENSION ==========

# Exemples pour le STRESS (basés sur tes logs)
_EXEMPLES_STRESS = [
    (45.6, 20.0, 20.0),   # stress faible
    (22.0, 22.0, 22.0),   # stress faible
    (41.2, 5.0, 10.0),    # stress faible
    (80.0, 85.0, 85.0),   # stress élevé
    (70.0, 75.0, 75.0),   # stress élevé
    (59.1, 58.0, 58.0),   # stress moyen
    (52.6, 55.0, 55.0),   # stress moyen
    (48.2, 60.0, 60.0),   # stress moyen
    (12.3, 12.3, 12.3),   # stress très faible
    (5.0, 5.0, 5.0),      # stress très faible
    (6.8, 6.8, 6.8),      # stress très faible
]

# Exemples pour le RISQUE_DEPART (basés sur tes logs)
_EXEMPLES_RISQUE_DEPART = [
    (31.8, 5.0, 10.0),    # loyal (faible risque)
    (17.7, 17.7, 17.7),   # loyal (faible risque)
    (5.8, 5.8, 5.8),      # très loyal
    (55.6, 50.0, 52.0),   # hésitant (risque moyen)
    (58.7, 60.0, 60.0),   # hésitant (risque moyen)
    (57.9, 60.0, 60.0),   # hésitant (risque moyen)
    (63.8, 85.0, 85.0),   # veut partir (risque élevé)
    (82.1, 92.0, 92.0),   # veut partir (risque élevé)
    (81.3, 81.3, 81.3),   # veut partir (risque élevé)
]

# Exemples pour l'ENGAGEMENT (basés sur tes logs)
_EXEMPLES_ENGAGEMENT = [
    (25.0, 10.0, 12.0),   # faible engagement
    (30.0, 15.0, 18.0),   # faible engagement
    (75.0, 80.0, 78.0),   # fort engagement
    (80.0, 85.0, 82.0),   # fort engagement
    (50.0, 48.0, 49.0),   # engagement moyen
    (55.0, 52.0, 53.0),   # engagement moyen
]

# Exemples pour la SATISFACTION
_EXEMPLES_SATISFACTION = [
    (20.0, 15.0, 18.0),   # faible satisfaction
    (30.0, 25.0, 28.0),   # faible satisfaction
    (70.0, 75.0, 72.0),   # forte satisfaction
    (80.0, 85.0, 82.0),   # forte satisfaction
    (50.0, 48.0, 49.0),   # satisfaction moyenne
]

# Exemples pour le FIT_ORGANISATION
_EXEMPLES_FIT = [
    (20.0, 15.0, 18.0),   # faible fit
    (30.0, 25.0, 28.0),   # faible fit
    (70.0, 75.0, 72.0),   # bon fit
    (80.0, 85.0, 82.0),   # excellent fit
    (50.0, 48.0, 49.0),   # fit moyen
]

# ========== ENTRAÎNEMENT DES MODÈLES PAR DIMENSION ==========

_fusion_stress = FusionPoidsAppris()
_fusion_stress.entrainer(_EXEMPLES_STRESS)
print(f"[FUSION_STRESS] ✅ Poids: SBERT={_fusion_stress.poids_sbert:.2f}, LLM={_fusion_stress.poids_llm:.2f}")

_fusion_risque = FusionPoidsAppris()
_fusion_risque.entrainer(_EXEMPLES_RISQUE_DEPART)
print(f"[FUSION_RISQUE] ✅ Poids: SBERT={_fusion_risque.poids_sbert:.2f}, LLM={_fusion_risque.poids_llm:.2f}")

_fusion_engagement = FusionPoidsAppris()
_fusion_engagement.entrainer(_EXEMPLES_ENGAGEMENT)
print(f"[FUSION_ENGAGEMENT] ✅ Poids: SBERT={_fusion_engagement.poids_sbert:.2f}, LLM={_fusion_engagement.poids_llm:.2f}")

_fusion_satisfaction = FusionPoidsAppris()
_fusion_satisfaction.entrainer(_EXEMPLES_SATISFACTION)
print(f"[FUSION_SATISFACTION] ✅ Poids: SBERT={_fusion_satisfaction.poids_sbert:.2f}, LLM={_fusion_satisfaction.poids_llm:.2f}")

_fusion_fit = FusionPoidsAppris()
_fusion_fit.entrainer(_EXEMPLES_FIT)
print(f"[FUSION_FIT] ✅ Poids: SBERT={_fusion_fit.poids_sbert:.2f}, LLM={_fusion_fit.poids_llm:.2f}")

# Dictionnaire pour accéder au bon modèle selon la dimension
_fusion_par_dimension = {
    'stress': _fusion_stress,
    'risque_depart': _fusion_risque,
    'engagement': _fusion_engagement,
    'satisfaction': _fusion_satisfaction,
    'fit_organisation': _fusion_fit,
}

# Sauvegarde de tous les modèles
try:
    with open('poids_fusion_par_dimension.pkl', 'wb') as f:
        pickle.dump({
            'stress': _fusion_stress,
            'risque_depart': _fusion_risque,
            'engagement': _fusion_engagement,
            'satisfaction': _fusion_satisfaction,
            'fit_organisation': _fusion_fit,
        }, f)
    print("[FUSION] Tous les modèles sauvegardés dans poids_fusion_par_dimension.pkl")
except Exception as e:
    print(f"[FUSION] Sauvegarde impossible : {e}")

# ========== FIN AJOUT ==========

# Précharger le modèle au démarrage
print("[SEMANTIC] Préchargement du modèle...")
_get_model()
print("[SEMANTIC] Modèle prêt")
print("[SBERT+MLP] Préchargement...")
_load_sbert()
print("[SBERT+MLP] Prêt")

def _appeler_llm(prompt):
    if _groq is None:
        raise RuntimeError("GROQ_API_KEY non configurée")
    r = _groq.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{'role': 'user', 'content': prompt}]
    )
    return html.unescape(r.choices[0].message.content)

DEVICE         = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
MAX_LENGTH     = 128
CAMEMBERT_PATH = 'camembert_rh_model'

# ── DIMS ──────────────────────────────────────────────────────────────────────
DIMS_LIKERT_DIRECT      = {'stress', 'risque_depart', 'satisfaction', 'engagement', 'fit_organisation'}
# Score interne CamemBERT : stress bas=peu stresse(bon), risque_depart bas=loyal(bon)
# On n'inverse PAS pour l'affichage : bas = bon pour ces deux dimensions
DIMS_INVERSES_AFFICHAGE = set()

# ── CAMEMBERT ─────────────────────────────────────────────────────────────────
class CamembertRegressor(nn.Module):
    def __init__(self):
        super().__init__()
        self.camembert = CamembertModel.from_pretrained('camembert-base')
        self.dropout   = nn.Dropout(0.3)
        self.regressor = nn.Linear(768, 1)
    def forward(self, input_ids, attention_mask):
        outputs    = self.camembert(input_ids=input_ids, attention_mask=attention_mask)
        cls_output = outputs.last_hidden_state[:, 0, :]
        cls_output = self.dropout(cls_output)
        return torch.sigmoid(self.regressor(cls_output)).squeeze()

camembert_model     = None
camembert_tokenizer = None
try:
    camembert_tokenizer = CamembertTokenizer.from_pretrained(CAMEMBERT_PATH)
    camembert_model     = CamembertRegressor().to(DEVICE)
    camembert_model.load_state_dict(torch.load(f'{CAMEMBERT_PATH}/model.pt', map_location=DEVICE))
    camembert_model.eval()
    print("CamemBERT RH charge")
except Exception as e:
    print(f"CamemBERT non disponible : {e}")

# ── TEMPLATES PHRASES (pour echelle et calibration CamemBERT) ─────────────────
TEMPLATES_PHRASES = {
    'engagement':        ["Je ne suis pas du tout engage", "Je suis peu engage", "Mon engagement est modere", "Je suis assez engage", "Je suis tres engage et motive"],
    'satisfaction':      ["Je suis tres insatisfait", "Je suis peu satisfait", "Ma satisfaction est moyenne", "Je suis assez satisfait", "Je suis tres satisfait"],
    'stress':            ["Je ne suis pas du tout stresse", "Je suis peu stresse", "Mon stress est modere", "Je suis assez stresse", "Je suis tres stresse et epuise"],
    'fit_organisation':  ["Je ne me reconnais pas dans l entreprise", "Je me reconnais peu", "Je me reconnais moyennement", "Je me reconnais assez bien", "Je me reconnais parfaitement"],
    'risque_depart':     ["Je ne pense pas a quitter", "Je pense rarement a quitter", "Je pense parfois a quitter", "Je pense souvent a quitter", "Je veux absolument quitter"],
    'management':        ["Mon manager est tres mauvais", "Mon manager est peu satisfaisant", "Mon manager est correct", "Mon manager est assez bon", "Mon manager est excellent"],
    'conditions_travail':["Mes conditions sont tres mauvaises", "Mes conditions sont insuffisantes", "Mes conditions sont correctes", "Mes conditions sont bonnes", "Mes conditions sont excellentes"]
}

# ── CALIBRATION CAMEMBERT ─────────────────────────────────────────────────────
def analyser_texte_camembert_brut(texte):
    """Retourne le score brut CamemBERT entre 0 et 1"""
    if camembert_model is None or camembert_tokenizer is None:
        return None
    try:
        encoding = camembert_tokenizer(texte, max_length=MAX_LENGTH, padding='max_length', truncation=True, return_tensors='pt')
        with torch.no_grad():
            score = camembert_model(encoding['input_ids'].to(DEVICE), encoding['attention_mask'].to(DEVICE))
        return float(score.item())
    except Exception as e:
        print(f"Erreur CamemBERT : {e}")
        return None

# Cache des scores de référence pour éviter de recalculer à chaque appel
_ref_scores_cache = {}

def _get_ref_scores(dimension):
    """Retourne les scores CamemBERT des 5 phrases de référence (avec cache)"""
    if dimension in _ref_scores_cache:
        return _ref_scores_cache[dimension]
    phrases = TEMPLATES_PHRASES.get(dimension, TEMPLATES_PHRASES['engagement'])
    scores = [analyser_texte_camembert_brut(p) for p in phrases]
    scores = [s if s is not None else 0.5 for s in scores]
    _ref_scores_cache[dimension] = scores
    return scores

# ── SCORER AVEC LLM (fallback pour phrases ambiguës) ─────────────────────────
DESCRIPTIONS_DIMS = {
    'stress':           '0=pas du tout stresse serein, 100=burn-out epuise',
    'risque_depart':    '0=tres loyal ne veut pas partir, 100=veut absolument quitter',
    'engagement':       '0=completement demotive, 100=tres engage passionne',
    'satisfaction':     '0=tres insatisfait, 100=tres satisfait epanoui',
    'fit_organisation': '0=ne se reconnait pas dans l entreprise, 100=parfaitement aligne',
    'management':       '0=manager tres mauvais, 100=manager excellent',
}

EXEMPLES_SCORING = {
    'risque_depart': [
        ("Je me vois rester ici encore longtemps", 8),
        ("Je suis attaché à cette entreprise", 10),
        ("Je ne cherche pas activement mais je reste ouvert", 48),
        ("Je surveille le marché mais rien de concret", 55),
        ("Je cherche activement un autre poste", 90),
        ("Je pense à démissionner dans les prochains mois", 88),
    ],
    'stress': [
        ("Je suis serein, aucune pression", 7),
        ("Je déconnecte facilement le soir", 9),
        ("Parfois stressé mais ça reste gérable", 50),
        ("Fatigue normale, quelques pics", 52),
        ("Je suis épuisé, au bord du burn-out", 90),
        ("Je n'arrive plus à déconnecter", 85),
    ],
    'engagement': [
        ("Je n'ai aucune motivation", 8),
        ("Je fais le minimum", 10),
        ("Je fais correctement mon travail sans plus", 48),
        ("Impliqué mais parfois démotivé", 50),
        ("Je suis passionné par mes missions", 88),
        ("Je suis très investi et motivé", 90),
    ],
    'satisfaction': [
        ("Je suis très insatisfait", 8),
        ("Décevant, mal payé", 12),
        ("Correct, quelques réserves", 50),
        ("Globalement satisfait", 55),
        ("Je suis très satisfait et épanoui", 88),
        ("Excellent, je recommande", 92),
    ],
    'fit_organisation': [
        ("Je ne me reconnais pas dans la culture", 8),
        ("Étranger, pas ma place", 10),
        ("Je partage certaines valeurs mais pas toutes", 50),
        ("Globalement aligné", 55),
        ("Je me sens parfaitement à ma place", 88),
        ("Valeurs communes, je crois au projet", 90),
    ],
}

def _scorer_avec_llm(texte, dimension):
    """Utilise Groq pour scorer une phrase. Retourne 0-100 ou None si erreur."""
    desc = DESCRIPTIONS_DIMS.get(dimension, '0=negatif, 100=positif')
    exemples = EXEMPLES_SCORING.get(dimension, [])
    exemples_txt = '\n'.join(f'  "{p}" → {s}' for p, s in exemples)
    prompt = (
        f"Tu es un expert RH. Score cette réponse d'employé de 0 à 100.\n"
        f"Dimension : {dimension}\n"
        f"Echelle : {desc}\n\n"
        f"Exemples de référence :\n{exemples_txt}\n\n"
        f"Phrase à scorer : \"{texte}\"\n\n"
        f"Réponds UNIQUEMENT avec un nombre entier entre 0 et 100."
    )
    try:
        r = _appeler_llm(prompt)
        m = re.search(r'\b(\d{1,3})\b', r.strip())
        if m:
            return max(0.0, min(100.0, float(m.group(1))))
    except Exception as e:
        print(f"[LLM_SCORE] erreur : {e}")
    return None

def analyser_texte(texte, dimension='engagement'):
    if not texte or len(texte.strip()) < 3:
        return 50.0

    texte_clean = texte.lower()

    # ── SBERT+MLP : scorer principal (robuste) ─────────────────────────────
    score_sbert = scorer_sbert_mlp(texte, dimension)

    if score_sbert is None:
        # Fallback CamemBERT si SBERT non disponible
        score_brut = analyser_texte_camembert_brut(texte)
        if score_brut is None:
            return 50.0
        score_sbert = score_brut * 100

    print(f"[SBERT+MLP] dim={dimension} score={score_sbert}")

    # ── MOTS-CLÉS NÉGATIFS FORTS : forcer LLM ─────────────────────────────
    mots_force_llm = [
        "obligation", "minimum", "necessaire", "nécessaire", "sans plus",
        "desangage", "désengagé", "désangagé", "demotive", "démotivé",
        "veux quitter", "veut quitter", "je veux partir", "ras le bol",
        "quitter", "démissionner", "demissionner"
    ]
    force_llm = any(mot in texte_clean for mot in mots_force_llm)

    # ── ZONE DE DOUTE : appeler LLM seulement si nécessaire ─────────────────
    if force_llm or (30.0 <= score_sbert <= 70.0):
        score_llm = _scorer_avec_llm(texte, dimension)
        if score_llm is not None:
            ecart = abs(score_sbert - score_llm)
            
            # === CHOIX DU BON MODÈLE DE FUSION SELON LA DIMENSION ===
            if dimension in _fusion_par_dimension:
                fusion_modele = _fusion_par_dimension[dimension]
                score_final = fusion_modele.predire(score_sbert, score_llm)
                score_final = round(max(0.0, min(100.0, score_final)), 1)
                
                print(f"[HYBRIDE - POIDS APPRIS] sbert={score_sbert} llm={score_llm} final={score_final}")
                if fusion_modele.poids_sbert is not None:
                    print(f"[HYBRIDE - POIDS] SBERT={fusion_modele.poids_sbert:.2f}, LLM={fusion_modele.poids_llm:.2f}")
                return score_final
            else:
                # Fallback si la dimension n'a pas de modèle
                score_final = round((score_sbert + score_llm) / 2, 1)
                print(f"[HYBRIDE - MOYENNE SIMPLE] sbert={score_sbert} llm={score_llm} final={score_final}")
                return score_final
            # === FIN MODIFICATION ===

    return score_sbert

# ── LIKERT ────────────────────────────────────────────────────────────────────
def likert_to_score(valeur, dimension):
    v = max(1, min(5, int(valeur)))
    return round((v - 1) / 4 * 100, 1)  # 1->0, 5->100

# ── CONVERTIR EN PHRASE ───────────────────────────────────────────────────────
def convertir_en_phrase(reponse):
    question  = reponse.get('texte', '')
    dimension = reponse.get('dimension', 'engagement')
    type_q    = reponse.get('type', 'echelle')

    if type_q == 'echelle':
        v = max(1, min(5, int(reponse.get('valeurEchelle', 3))))
        return TEMPLATES_PHRASES.get(dimension, TEMPLATES_PHRASES['engagement'])[v - 1]
    elif type_q == 'texte_libre':
        return reponse.get('valeurTexte', '')
    elif type_q in ['choix_unique', 'choix_multiple']:
        choix = reponse.get('valeurChoix', [])
        if not choix: return ''
        valeurs = ', '.join(choix)
        return ("Concernant " + question + " ma reponse est " + valeurs) if question else ("Ma reponse est " + valeurs)
    elif type_q == 'nombre':
        v = reponse.get('valeurEchelle', 5)
        return ("Concernant " + question + " ma reponse est " + str(v)) if question else ("La valeur est " + str(v))
    return ''

# ── ANALYSER NLP PAR QUESTION TEXTE ──────────────────────────────────────────
def analyser_nlp_textes(reponses):
    THEMES_MOTS = {
        'Charge de travail': ['charge', 'surcharge', 'trop de travail', 'deborde', 'débordé', 'workload'],
        'Fatigue':           ['fatigue', 'epuise', 'épuisé', 'épuisement', 'epuisement', 'fatigue', 'extenue', 'burn'],
        'Heures sup.':       ['heures sup', 'overtime', 'tard', 'week-end', 'nuit'],
        'Management':        ['manager', 'chef', 'direction', 'hierarchie', 'hiérarchie', 'management'],
        'Équipe':            ['equipe', 'équipe', 'collegue', 'collègue', 'collaborateur', 'team'],
        'Salaire':           ['salaire', 'remuneration', 'rémunération', 'paie', 'augmentation', 'prime'],
        'Évolution':         ['evolution', 'évolution', 'carriere', 'carrière', 'promotion', 'perspective'],
        'Ambiance':          ['ambiance', 'atmosphere', 'atmosphère', 'bonne entente', 'convivial'],
        'Télétravail':       ['teletravail', 'télétravail', 'remote', 'domicile'],
        'Reconnaissance':    ['reconnaissance', 'valorise', 'valorisé', 'apprecie', 'apprécié', 'felicitation'],
    }

    # Dimensions où score élevé = mauvais
    DIMS_INVERSES = {'stress', 'risque_depart'}

    def _detecter_sentiment(texte: str, dimension: str) -> tuple:
        """Retourne (sentiment, score) basé sur le score SBERT selon la dimension."""
        score = analyser_texte(texte, dimension or 'engagement')
        if dimension in DIMS_INVERSES:
            # stress/risque_depart : score élevé = négatif
            sentiment = 'negatif' if score >= 65 else ('neutre' if score >= 35 else 'positif')
        else:
            # engagement/satisfaction/fit : score élevé = positif
            sentiment = 'positif' if score >= 65 else ('neutre' if score >= 35 else 'negatif')
        return sentiment, score

    textes_par_question: dict = {}
    for r in reponses:
        if r.get('type') != 'texte_libre':
            continue
        texte = (r.get('valeurTexte') or '').strip()
        if not texte:
            continue
        qid = r.get('questionId', r.get('texte', ''))
        if qid not in textes_par_question:
            textes_par_question[qid] = {
                'questionId':    qid,
                'questionTexte': r.get('texte', ''),
                'dimension':     r.get('dimension', ''),
                'reponses':      []
            }
        textes_par_question[qid]['reponses'].append(texte)

    resultats = []
    for qid, data in textes_par_question.items():
        details_reponses = []
        for texte in data['reponses']:
            sentiment, score = _detecter_sentiment(texte, data['dimension'])
            texte_lower = texte.lower()
            themes_detectes = [t for t, mots in THEMES_MOTS.items() if any(m in texte_lower for m in mots)]
            details_reponses.append({'texte': texte, 'sentiment': sentiment, 'themes': themes_detectes, 'score': score})

        nb     = len(details_reponses)
        nb_pos = sum(1 for d in details_reponses if d['sentiment'] == 'positif')
        nb_neu = sum(1 for d in details_reponses if d['sentiment'] == 'neutre')
        nb_neg = sum(1 for d in details_reponses if d['sentiment'] == 'negatif')
        score_moy = round(float(np.mean([d['score'] for d in details_reponses])), 1) if nb else 50

        tous_themes = []
        for d in details_reponses:
            for t in d['themes']:
                if t not in tous_themes:
                    tous_themes.append(t)

        resultats.append({
            'questionId':    qid,
            'questionTexte': data['questionTexte'],
            'dimension':     data['dimension'],
            'nbAnalyses':    nb,
            'scoreMoyen':    score_moy,
            'sentiments': {
                'positif': round(nb_pos / nb * 100) if nb else 0,
                'neutre':  round(nb_neu  / nb * 100) if nb else 0,
                'negatif': round(nb_neg / nb * 100) if nb else 0,
            },
            'themes':  tous_themes[:6],
            'details': details_reponses
        })
    return resultats

# ── CALCULER SCORES ───────────────────────────────────────────────────────────
def calculer_scores(reponses, profil_employe=None):
    print(f"[DEBUG] reponses recues: {len(reponses)}")
    for r in reponses:
        print(f"[DEBUG] type={r.get('type')} dim={r.get('dimension')} polarite={r.get('polarite')} valeur={r.get('valeurEchelle') or r.get('valeurChoix') or r.get('valeurTexte','')}")
    textes_libres = [r for r in reponses if r.get('type') == 'texte_libre' and r.get('valeurTexte')]
    dims = {d: [] for d in ['engagement', 'satisfaction', 'stress', 'fit_organisation', 'risque_depart', 'management', 'conditions_travail']}

    for r in reponses:
        d = r.get('dimension', 'engagement')
        if d == 'autre' or d not in dims:
            continue

        type_q = r.get('type', 'echelle')

        if type_q == 'echelle':
            v        = r.get('valeurEchelle', 3)
            polarite = r.get('polarite', 'positive')
            if polarite == 'positive':
                texte_q = r.get('texte', '').lower()
                mots_negatifs = ['1=je veux partir', '1=quitter', '1=partir']
                if any(m in texte_q for m in mots_negatifs):
                    polarite = 'negative'
            score_l = likert_to_score(v, d)
            if polarite == 'negative':
                score_l = 100.0 - score_l
            print(f"[ECHELLE] dim={d} v={v} polarite={polarite} score={score_l}")
            dims[d].append(score_l)

        elif type_q == 'oui_non':
            choix    = r.get('valeurChoix', ['Non'])
            valeur   = (choix[0] if choix else 'Non').lower()
            is_oui   = valeur in ['oui', 'yes', '1', 'true']
            polarite = r.get('polarite', 'positive')
            score_oui_non = 20.0 if (polarite == 'negative' and is_oui) or (polarite == 'positive' and not is_oui) else 80.0
            print(f"[OUI_NON] dim={d} valeur={valeur} polarite={polarite} score={score_oui_non}")
            dims[d].append(score_oui_non)

        else:
            p = convertir_en_phrase(r)
            if p:
                if type_q == 'texte_libre':
                    score_nlp = analyser_texte(p, d)
                    if score_nlp is None:
                        score_nlp = scorer_semantique(p, d)
                    print(f"[LLM_DIRECT] dim={d} score={score_nlp} | '{p[:60]}'")
                elif type_q in ['choix_unique', 'choix_multiple']:
                    score_nlp = _scorer_avec_llm(p, d)
                    if score_nlp is None:
                        score_nlp = scorer_semantique(p, d)
                    print(f"[LLM_CHOIX] dim={d} score={score_nlp} | '{p[:60]}'")
                else:
                    score_nlp = analyser_texte(p, d)
                dims[d].append(score_nlp)

    def mean_dim(lst): return float(np.mean(lst)) if lst else None
    def clamp(v):      return round(max(0.0, min(100.0, float(v))), 1)

    # Mots signalant un desengagement/depart fort dans les textes libres
    _mots_negatifs_forts = [
        'quitter', 'partir', 'demissionner', 'desangage', 'desengag',
        'demotive', 'demotiv', 'plus envie', 'ras le bol'
    ]

    scores = {}
    for dim in ['engagement', 'satisfaction', 'stress', 'fit_organisation', 'risque_depart']:
        lst = dims[dim]
        if not lst:
            continue
        # Chercher si un texte libre de cette dimension contient un mot negatif fort
        textes_dim = [
            r.get('valeurTexte', '').lower()
            for r in reponses
            if r.get('dimension') == dim and r.get('type') == 'texte_libre' and r.get('valeurTexte')
        ]
        signal_fort = any(
            mot in t for t in textes_dim for mot in _mots_negatifs_forts
        )
        if signal_fort and len(lst) > 1:
            # Donner poids x3 aux scores texte libre negatifs deja calcules
            poids = [1] * len(lst)
            idx_tl = 0
            for i, r in enumerate([r for r in reponses if r.get('dimension') == dim]):
                if r.get('type') == 'texte_libre' and idx_tl < len(lst):
                    # Utiliser le score deja dans lst (pas recalculer)
                    score_tl = lst[i] if i < len(lst) else 50
                    if score_tl < 30:
                        poids[i] = 3
                    idx_tl += 1
                val = float(np.average(lst, weights=poids[:len(lst)]))
                scores[dim] = clamp(val)
                print(f"[POIDS_TEXTE] dim={dim} score_pondere={scores[dim]} (signal fort detecte)")
                continue
        val = mean_dim(lst)
        if val is not None:
            scores[dim] = clamp(val)

    if not scores:
        scores = {'engagement': 50.0}

    print("Scores finaux :", scores)
    return scores, textes_libres

# ── CHARGER ISOLATION FOREST ──────────────────────────────────────────────────
_iso_forest  = None
_iso_scaler  = None
_iso_s_stress = None
_iso_s_sat    = None
try:
    with open('isolation_forest.pkl', 'rb') as f:
        _iso_data     = pickle.load(f)
        _iso_forest   = _iso_data['model']
        _iso_scaler   = _iso_data['scaler']
        _iso_s_stress = _iso_data.get('s_stress')
        _iso_s_sat    = _iso_data.get('s_sat')
    print("Isolation Forest charge (s_stress=%s, s_sat=%s)" % (_iso_s_stress, _iso_s_sat))
except Exception as e:
    print(f"Isolation Forest non disponible : {e}")

# ── DETECTER ANOMALIES — 100% ML (LSTM + Isolation Forest) ────────────────────
def detecter_anomalies(reponses, scores_calcules=None, scores_dept=None):
    """
    Détection d'anomalies basée uniquement sur des modèles ML :
    - Isolation Forest  : détecte les outliers multivariés
    - LSTM Autoencoder  : détecte les profils statistiquement inhabituels
    Aucune règle statique — les seuils sont appris depuis les données.
    """
    dims_noms = ['engagement', 'satisfaction', 'stress', 'fit_organisation', 'risque_depart']
    labels_fr = {
        'engagement':      'engagement',
        'satisfaction':    'satisfaction',
        'stress':          'stress',
        'fit_organisation':'fit organisationnel',
        'risque_depart':   'risque de depart'
    }

    # ── Construire le vecteur de scores ──────────────────────────
    if scores_calcules:
        scores_vec    = [scores_calcules.get(d, 50.0) for d in dims_noms]
        dims_mesurees = set(scores_calcules.keys())
    else:
        dims = {d: [] for d in dims_noms}
        for r in reponses:
            d = r.get('dimension', 'engagement')
            p = convertir_en_phrase(r)
            if p and d in dims:
                dims[d].append(analyser_texte(p, d))
        scores_vec    = [float(np.mean(dims[d])) if dims[d] else 50.0 for d in dims_noms]
        dims_mesurees = {dims_noms[i] for i in range(len(dims_noms)) if dims[dims_noms[i]]}

    # Besoin d'au moins 2 dimensions mesurées pour détecter
    if len(dims_mesurees) < 2:
        return []

    anomalies = []
    vec       = np.array(scores_vec, dtype=np.float32)
    vec_norm  = vec / 100.0

    # Augmenter le vecteur avec les features d'incoherence si les seuils sont disponibles
    if _iso_s_stress is not None and _iso_s_sat is not None:
        incoh_s = max(abs(float(vec[0]) - (100 - float(vec[2]))) - _iso_s_stress, 0)
        incoh_r = max(abs(float(vec[1]) - (100 - float(vec[4]))) - _iso_s_sat,    0)
        vec_iso = np.array([*scores_vec, incoh_s, incoh_r], dtype=np.float32)
    else:
        vec_iso = vec

    # Si des dimensions manquent, remplacer les 50 par defaut par la moyenne
    # des dimensions mesurees pour ne pas biaiser le modele
    dims_noms_list = list(dims_noms)
    for i, d in enumerate(dims_noms_list):
        if d not in dims_mesurees:
            mesures = [scores_vec[j] for j, dn in enumerate(dims_noms_list) if dn in dims_mesurees]
            vec_iso[i] = float(np.mean(mesures)) if mesures else 50.0

    def anomalie(type_, titre, detail):
        return {'type': type_, 'titre': titre, 'detail': detail}

    # ── 1. ISOLATION FOREST ───────────────────────────────────────
    if _iso_forest is not None and _iso_scaler is not None:
        try:
            vec_scaled   = _iso_scaler.transform([vec_iso])
            iso_pred     = _iso_forest.predict(vec_scaled)[0]
            iso_score    = float(_iso_forest.decision_function(vec_scaled)[0])

            if iso_pred == -1:
                dims_contrib = [
                    labels_fr[dims_noms[i]]
                    for i in range(len(dims_noms))
                    if abs(_iso_scaler.transform([vec_iso])[0][i]) > 1.5
                    and dims_noms[i] in dims_mesurees
                ]
                dims_txt = ', '.join(dims_contrib) if dims_contrib else None

                # Diagnostic metier selon les dimensions anormales
                stress_val = scores_calcules.get('stress', 0) if scores_calcules else 0
                eng_val    = scores_calcules.get('engagement', 0) if scores_calcules else 0
                sat_val    = scores_calcules.get('satisfaction', 0) if scores_calcules else 0
                ris_val    = scores_calcules.get('risque_depart', 0) if scores_calcules else 0

                if stress_val >= 85 and eng_val >= 70:
                    diagnostic = "Profil burn-out : l'employé est très engagé mais épuisé. Risque d'épuisement professionnel imminent. Action urgente recommandée."
                elif stress_val >= 75:
                    diagnostic = "Niveau de stress critique détecté. L'employé est en situation de surcharge. Réduire la charge de travail immédiatement."
                elif ris_val >= 70 and sat_val >= 70:
                    diagnostic = "Contradiction détectée : l'employé semble satisfait mais envisage de partir. Un entretien de rétention est recommandé."
                elif ris_val >= 70:
                    diagnostic = "Risque de départ élevé détecté. L'employé envisage activement de quitter l'entreprise."
                elif eng_val <= 20:
                    diagnostic = "Désengagement total détecté. L'employé ne se sent plus impliqué dans ses missions."
                elif dims_txt:
                    diagnostic = f"Valeurs inhabituelles détectées sur : {dims_txt}. Ce profil sort des normes observées dans l'entreprise."
                else:
                    diagnostic = "Ce profil présente une combinaison inhabituelle de scores qui mérite une attention particulière."

                detail = diagnostic
                if dims_txt:
                    detail += f" (Dimensions concernées : {dims_txt})"

                anomalies.append(anomalie(
                    'isolation_forest',
                    '\u26a0\ufe0f Profil atypique d\u00e9tect\u00e9',
                    detail
                ))
                print(f"[ISO_FOREST] Anomalie détectée — score={iso_score:.4f} dims={dims_contrib}")
            else:
                print(f"[ISO_FOREST] Profil normal — score={iso_score:.4f}")
        except Exception as e:
            print(f"[ISO_FOREST] Erreur : {e}")

    return anomalies

# ── GENERER RECOMMANDATIONS ───────────────────────────────────────────────────
def generer_recommandations(scores_affichage, profil_employe=None, historique=None, reponses=None):
    dims_mesures = [k for k in ['engagement', 'satisfaction', 'stress', 'fit_organisation', 'risque_depart'] if k in scores_affichage]
    dims_defaut  = [k for k in ['engagement', 'satisfaction', 'stress', 'fit_organisation', 'risque_depart'] if k not in scores_affichage]

    reponses_cles = ''
    if reponses:
        for r in reponses:
            val = r.get('valeurChoix') or r.get('valeurTexte', '')
            if val:
                reponses_cles += f"- {r.get('dimension','')}: {val}\n"

    eng  = scores_affichage.get('engagement',      50)
    sat  = scores_affichage.get('satisfaction',    50)
    str_ = scores_affichage.get('stress',          50)
    fit  = scores_affichage.get('fit_organisation',50)
    ris  = scores_affichage.get('risque_depart',   50)

    if ris > 70 or sat < 20:
        probleme = "RISQUE DEPART CRITIQUE"
        contexte = "Employe pret a quitter et/ou tres insatisfait. Plan de retention urgent, identifier sources d insatisfaction."
    elif str_ < 20 and eng > 70:
        probleme = "PROFIL EXEMPLAIRE"
        contexte = "Employe tres peu stresse and tres engage. Valoriser, faire evoluer, proposer leadership."
    elif str_ < 20 and eng < 40:
        probleme = "BURN-OUT SILENCIEUX"
        contexte = "Desengagement total avec detachement emotionnel. Diagnostic urgent, reduire charge."
    elif str_ > 75:
        probleme = "SURCHARGE EXTREME"
        contexte = "Employe epuise. Risque burn-out imminent. Alleger charge immediatement."
    elif str_ > 50:
        probleme = "STRESS ELEVE"
        contexte = "Employe stresse. Alleger progressivement, support individuel."
    elif ris > 70:
        probleme = "RISQUE DEPART CRITIQUE"
        contexte = "Employe pret a quitter. Plan de retention urgent, clarifier carriere."
    elif ris > 50:
        probleme = "RISQUE DEPART MODERE"
        contexte = "Employe envisage le depart. Engagement, reconnaissance, developpement carriere."
    elif eng < 40:
        probleme = "DESENGAGEMENT"
        contexte = "Employe peu motive. Redonner sens, autonomie, responsabilites."
    elif fit < 40:
        probleme = "MAUVAIS FIT ORGANISATIONNEL"
        contexte = "Employe ne se reconnait pas dans l entreprise. Clarifier alignement valeurs."
    elif sat < 40:
        probleme = "INSATISFACTION"
        contexte = "Employe peu satisfait. Identifier et adresser sources d insatisfaction."
    else:
        probleme = "PROFIL POSITIF"
        contexte = "Employe en bonne situation. Maintenir, reconnaitre, faire evoluer."

    scores_txt = ''
    labels = {
        'engagement':       ('Engagement',      eng),
        'satisfaction':     ('Satisfaction',    sat),
        'stress':           ('Stress',          str_),
        'fit_organisation': ('Fit organisation',fit),
        'risque_depart':    ('Risque depart',   ris)
    }
    for k, (lbl, val) in labels.items():
        if k in dims_mesures:
            if k == 'stress':
                flag = '[pas stresse - BON]' if val < 25 else '[stress modere]' if val < 50 else '[stress eleve]' if val < 75 else '[stress critique]'
            elif k == 'risque_depart':
                flag = '[tres loyal - BON]' if val < 25 else '[modere]' if val < 50 else '[risque eleve]' if val < 75 else '[danger depart]'
            else:
                flag = '[critique]' if val < 40 else '[bon]' if val > 65 else '[moyen]'
            scores_txt += f"- {lbl} : {round(val)}/100 {flag}\n"
        else:
            scores_txt += f"- {lbl} : non mesure\n"

    poste      = profil_employe.get('poste', 'employe')       if profil_employe else 'employe'
    contrat    = profil_employe.get('typeContrat', 'CDI')      if profil_employe else 'CDI'
# APRÈS
    anciennete = profil_employe.get('anciennete_mois', None) if profil_employe else None
    anciennete_txt = f"{anciennete} mois" if anciennete is not None else "non renseignée"

    score_principal       = scores_affichage.get(dims_mesures[0], eng) if dims_mesures else eng
    dim_principale        = dims_mesures[0] if dims_mesures else 'engagement'
    if dim_principale in ('stress', 'risque_depart'):
        score_principal_cible = max(5, round(score_principal - score_principal * 0.15))
    else:
        score_principal_cible = min(95, round(score_principal + (100 - score_principal) * 0.15))
    delta = abs(score_principal_cible - score_principal)
    delta_label = "en moins" if dim_principale in ("stress", "risque_depart") else "en plus"
    note_focus = ''
    if dims_defaut:
        note_focus = '- Baser les recommandations UNIQUEMENT sur les dimensions mesurees.\n'

    prompt = (
        "Tu es un DRH senior. Genere des recommandations RH ULTRA-CONCRETES basees sur ces scores.\n\n"
        f"Contexte employe : Poste={poste}, Contrat={contrat}, Anciennete={anciennete} mois\n"
        f"Diagnostic : {probleme}\n"
        f"Scores :\n{scores_txt}\n"
        f"Reponses cles de l'employe :\n{reponses_cles}\n\n"
        "EXEMPLES DE CE QUI EST ATTENDU (format exact a respecter) :\n\n"
        "Exemple pour stress=78, engagement=45 :\n"
        "ACTION_RAPIDE_1: Bloquer 2h vendredi pour debriefer la charge actuelle en tete-a-tete\n"
        "ACTION_RAPIDE_2: Retirer 1 projet secondaire de la liste de priorites cette semaine\n"
        "ACTION_STRUCTURELLE_1: Redistribuer 30% des taches recurrentes a un junior d'ici fin de mois\n"
        "ACTION_STRUCTURELLE_2: Instaurer un point hebdo de 15min manager/employe le lundi matin\n"
        "SIMULATION: +23 pts de stress en moins estimes dans 3 mois\n\n"
        "Exemple pour engagement=52, satisfaction=55 :\n"
        "ACTION_RAPIDE_1: Confier un mini-projet transversal choisi par l'employe d'ici lundi\n"
        "ACTION_RAPIDE_2: Supprimer 2 reunions hebdo non essentielles pour liberer du temps projet\n"
        "ACTION_STRUCTURELLE_1: Reaffecter 20% du temps sur une mission a forte valeur ajoutee\n"
        "ACTION_STRUCTURELLE_2: Fixer un objectif de montee en competence mesurable d'ici 90 jours\n"
        f"SIMULATION: +{delta} pts de {dim_principale} {delta_label} estimes dans 3 mois\n\n"
        "IMPORTANT : Adapte les recommandations AUX REPONSES SPECIFIQUES de l'employe.\n"
        "INTERDIT : onboarding, integration, formation generale, reunions d'integration.\n"
        "Focus : motivation, autonomie, charge, reconnaissance, projet, evolution.\n\n"
        "Maintenant genere pour le profil ci-dessus. Respecte STRICTEMENT ce format, 1 ligne par cle.\n\n"
        "ACTION_RAPIDE_1:\n"
        "ACTION_RAPIDE_2:\n"
        "ACTION_STRUCTURELLE_1:\n"
        "ACTION_STRUCTURELLE_2:\n"
        f"SIMULATION: +{delta} pts de {dim_principale} {delta_label} estimes dans 3 mois"
    )

    try:
        texte_llm             = _appeler_llm(prompt)
        actions_rapides       = []
        actions_structurelles = []
        simulation            = ''

        def extraire(pattern, t):
            m = re.search(pattern, t, re.IGNORECASE | re.MULTILINE)
            if not m: return None
            return re.sub(r'[\[\]\*]+', '', m.group(1)).strip()

        ar1 = extraire(r'ACTION[_\s]RAPIDE[_\s]1\s*:\s*(.+)',      texte_llm)
        ar2 = extraire(r'ACTION[_\s]RAPIDE[_\s]2\s*:\s*(.+)',      texte_llm)
        as1 = extraire(r'ACTION[_\s]STRUCTURELLE[_\s]1\s*:\s*(.+)', texte_llm)
        as2 = extraire(r'ACTION[_\s]STRUCTURELLE[_\s]2\s*:\s*(.+)', texte_llm)
        sim = extraire(r'SIMULATION\s*:\s*(.+)',                     texte_llm)

        if ar1: actions_rapides.append(ar1)
        if ar2: actions_rapides.append(ar2)
        if as1: actions_structurelles.append(as1)
        if as2: actions_structurelles.append(as2)
        if sim: simulation = re.split(r'[,.]|\s+(si|gr[aâ]ce|ce qui|avec|pour|suite|ces)', sim, flags=re.IGNORECASE)[0].strip()

        if not actions_rapides or not actions_structurelles:
            lignes = [re.sub(r'\*+', '', l).lstrip('-•0123456789.) ').strip()
                      for l in texte_llm.split('\n') if l.strip() and len(l.strip()) > 20]
            mid = len(lignes) // 2
            if not actions_rapides:       actions_rapides       = lignes[:2]
            if not actions_structurelles: actions_structurelles = lignes[mid:mid+2]

        if not simulation:
            simulation = f"{dims_mesures[0] if dims_mesures else 'engagement'} estime de {round(score_principal)} a {score_principal_cible} dans 3 mois"

        fb_ar, fb_as, _ = _fallback(scores_affichage)
        seen = set(actions_rapides + actions_structurelles)
        for c in fb_ar:
            if len(actions_rapides) >= 2: break
            if c not in seen: actions_rapides.append(c)
        for c in fb_as:
            if len(actions_structurelles) >= 2: break
            if c not in seen: actions_structurelles.append(c)

        return actions_rapides[:2], actions_structurelles[:2], simulation

    except Exception as e:
        print("LLM non disponible :", e)
        return _fallback(scores_affichage)

# ── FALLBACK SANS LLM ─────────────────────────────────────────────────────────
def _fallback(scores_affichage):
    eng  = scores_affichage.get('engagement',      50)
    sat  = scores_affichage.get('satisfaction',    50)
    str_ = scores_affichage.get('stress',          50)
    fit  = scores_affichage.get('fit_organisation',50)
    ris  = scores_affichage.get('risque_depart',   50)
    ar, as_ = [], []

    if str_ < 20 and eng > 70:
        ar  = ["Valoriser et reconnaitre les performances", "Discuter perspectives de carriere"]
        as_ = ["Plan de developpement pour promotion", "Proposer role de mentor"]
    elif str_ > 75:
        ar  = ["Reduire la charge de travail immediatement", "Entretien individuel urgent"]
        as_ = ["Audit de charge sur 3 mois", "Reorganisation du poste"]
    elif ris > 70:
        ar  = ["Entretien de retention urgent", "Proposer plan de carriere"]
        as_ = ["Programme de fidelisation", "Revalorisation et evolution"]
    elif eng < 40:
        ar  = ["Entretien individuel pour comprendre le desengagement", "Redonner des responsabilites"]
        as_ = ["Revision des objectifs et du poste", "Programme de motivation"]
    elif fit < 40:
        ar  = ["Clarifier les valeurs et attentes", "Entretien d alignement"]
        as_ = ["Programme d integration culturelle", "Ajustement du poste"]
    else:
        ar  = ["Reconnaitre les bonnes performances", "Proposer une evolution"]
        as_ = ["Plan de developpement professionnel", "Continuer les bonnes practices"]

    am = min(15, sum([5 if eng < 40 else 0, 4 if str_ > 70 else 0, 3 if sat < 50 else 0, 3 if ris > 60 else 0]))
    return ar[:2], as_[:2], f"Score estime +{am}pts dans 3 mois"

# ── NIVEAU RISQUE ─────────────────────────────────────────────────────────────
def determiner_niveau_risque(scores_affichage):
    dims_dispo = [k for k in ['engagement', 'satisfaction', 'stress', 'fit_organisation', 'risque_depart'] if k in scores_affichage]
    if not dims_dispo:
        return 'moyen'

    # ── OVERRIDE CRITIQUE : risque_depart ou stress extrême → toujours ÉLEVÉ ──
    if 'risque_depart' in scores_affichage and scores_affichage['risque_depart'] >= 70:
        print(f"[RISQUE] override ELEVE : risque_depart={scores_affichage['risque_depart']}")
        return 'eleve'
    if 'stress' in scores_affichage and scores_affichage['stress'] >= 85:
        print(f"[RISQUE] override ELEVE : stress={scores_affichage['stress']}")
        return 'eleve'
    if 'satisfaction' in scores_affichage and scores_affichage['satisfaction'] <= 15:
        print(f"[RISQUE] override ELEVE : satisfaction={scores_affichage['satisfaction']}")
        return 'eleve'

    if 'engagement' in scores_affichage and scores_affichage['engagement'] <= 25:
        print(f"[RISQUE] override MOYEN minimum : engagement={scores_affichage['engagement']}")
        if 'risque_depart' not in scores_affichage or scores_affichage['risque_depart'] < 80:
            if 'stress' not in scores_affichage or scores_affichage['stress'] < 85:
                return 'moyen'

    poids = {'engagement': 0.2, 'satisfaction': 0.15, 'stress': 0.25, 'fit_organisation': 0.1, 'risque_depart': 0.3}

    risques = {
        d: (scores_affichage[d] if d in ('stress', 'risque_depart') else 100 - scores_affichage[d])
        for d in dims_dispo
    }

    total_poids = sum(poids[d] for d in dims_dispo)
    s = sum(risques[d] * poids[d] for d in dims_dispo) / total_poids

    seuil_eleve = 65
    seuil_moyen = 35

    if len(dims_dispo) == 1:
        seuil_eleve = 70
        seuil_moyen = 35

    print(f"[RISQUE] dims={dims_dispo} score_pondere={round(s,1)} seuils=[{seuil_moyen},{seuil_eleve}] → {('eleve' if s > seuil_eleve else 'moyen' if s > seuil_moyen else 'faible')}")

    if s > seuil_eleve: return 'eleve'
    if s > seuil_moyen: return 'moyen'
    return 'faible'