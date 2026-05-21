import re
import numpy as np
import torch
import pickle
import html
import os
from torch import nn
from transformers import CamembertTokenizer, CamembertModel
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
_groq = Groq(api_key=os.environ.get("GROQ_API_KEY"))
from semantic_scorer import scorer_semantique, _get_model

# Précharger le modèle au démarrage
print("[SEMANTIC] Préchargement du modèle...")
_get_model()
print("[SEMANTIC] Modèle prêt")

def _appeler_llm(prompt):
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

# ── LSTM AUTOENCODER ──────────────────────────────────────────────────────────
class LSTMAutoencoder(nn.Module):
    def __init__(self, input_size=5, hidden_size=32, num_layers=2):
        super().__init__()
        self.encoder      = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True, dropout=0.2)
        self.decoder      = nn.LSTM(hidden_size, hidden_size, num_layers, batch_first=True, dropout=0.2)
        self.output_layer = nn.Linear(hidden_size, input_size)
        self.sigmoid      = nn.Sigmoid()
    def forward(self, x):
        encoded, _ = self.encoder(x)
        latent     = encoded[:, -1:, :].repeat(1, x.size(1), 1)
        decoded, _ = self.decoder(latent)
        return self.sigmoid(self.output_layer(decoded))

lstm_model  = None
lstm_config = None
try:
    lstm_config = pickle.load(open('lstm_config.pkl', 'rb'))
    lstm_model  = LSTMAutoencoder(hidden_size=lstm_config['hidden_size'], num_layers=lstm_config['num_layers']).to(DEVICE)
    lstm_model.load_state_dict(torch.load('lstm_autoencoder.pt', map_location=DEVICE))
    lstm_model.eval()
    print("LSTM Autoencoder charge")
except Exception as e:
    print(f"LSTM non disponible : {e}")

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

    # ── SÉCURITÉ : MOTS-CLÉS PIÈGES (Désengagement poli / faux positifs) ──
    mots_ambigus = [
        "obligation", "minimum", "necessaire", "nécessaire", "sans plus", "uniquement",
        "seulement", "responsabilite", "responsabilité", "respecter mes",
        "desangage", "désengagé", "désangagé", "desangagé", "demotive", "démotivé", "veux quitter", "veut quitter",
        "je veux partir", "envie de partir", "ras le bol", "plus envie", "plus motivation",
        "pas du tout motive", "pas motive", "quitter", "démissionner", "demissionner"
    ]
    texte_clean = texte.lower()
    force_llm = any(mot in texte_clean for mot in mots_ambigus)

    score_brut = analyser_texte_camembert_brut(texte)
    if score_brut is None:
        return 50.0

    ref_scores = _get_ref_scores(dimension)
    inverted   = ref_scores[0] > ref_scores[4]

    anchor_low  = min(ref_scores)
    anchor_high = max(ref_scores)

    span = anchor_high - anchor_low
    if span < 0.01:
        return 50.0

    margin = span * 0.2
    low    = anchor_low  - margin
    high   = anchor_high + margin

    score_norm = (score_brut - low) / (high - low)
    score_norm = max(0.0, min(1.0, score_norm))

    if inverted:
        score_camembert = round((1.0 - score_norm) * 100, 1)
    else:
        score_camembert = round(score_norm * 100, 1)

    print(f"[CAMEMBERT] dim={dimension} brut={round(score_brut,3)} calibre={score_camembert}")

    # ── HYBRIDE OPTIMISÉ : zone de doute élargie (20-80) OU mot-clé suspect détecté ──
    if force_llm or (10.0 <= score_camembert <= 90.0):
        score_llm = _scorer_avec_llm(texte, dimension)
        if score_llm is not None:
            # En cas de mot-clé piège détecté ou de contradiction flagrante (> 30 pts d'écart),
            # on outrepasse CamemBERT et on prend la décision sémantique fine du LLM.
            if force_llm or abs(score_camembert - score_llm) > 30:
                score_final = score_llm
                print(f"[HYBRIDE - CORRECTION SÉCURITÉ] camembert={score_camembert} llm={score_llm} final={score_final} (Forcé via LLM)")
            else:
                # Sinon, moyenne pondérée standard accordant plus de poids au LLM
                score_final = round((score_camembert * 0.3) + (score_llm * 0.7), 1)
                print(f"[HYBRIDE - COHÉRENCE] camembert={score_camembert} llm={score_llm} final={score_final}")
            return score_final

    return score_camembert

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
            # Donner poids x3 aux scores texte libre negatifs (< 30)
            scores_texte = [
                s for s, r in zip(
                    [analyser_texte(r.get('valeurTexte',''), dim) if r.get('type')=='texte_libre' else None for r in reponses if r.get('dimension')==dim],
                    [r for r in reponses if r.get('dimension')==dim]
                ) if s is not None and s < 30
            ]
            if scores_texte:
                poids = [1] * len(lst)
                for i, r in enumerate([r for r in reponses if r.get('dimension') == dim]):
                    if r.get('type') == 'texte_libre':
                        score_tl = analyser_texte(r.get('valeurTexte', ''), dim)
                        if score_tl is not None and score_tl < 30:
                            poids[i] = 3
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

# ── DETECTER ANOMALIES ────────────────────────────────────────────────────────
def detecter_anomalies(reponses, scores_calcules=None, scores_dept=None):
    anomalies = []
    dims_noms = ['engagement', 'satisfaction', 'stress', 'fit_organisation', 'risque_depart']
    labels_fr = {
        'engagement': 'engagement', 'satisfaction': 'satisfaction',
        'stress': 'stress', 'fit_organisation': 'fit organisationnel',
        'risque_depart': 'risque de depart'
    }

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

    scores_dict       = {dims_noms[i]: scores_vec[i] for i in range(len(dims_noms))}
    dims_mesures_list = [d for d in dims_noms if d in dims_mesurees]

    def anomalie(type_, titre, detail):
        return {'type': type_, 'titre': titre, 'detail': detail}

    # ── 1. REPONSES EXTREMES ──────────────────────────────────────────────────
    if len(dims_mesures_list) >= 3:
        nb_bas  = sum(1 for d in dims_mesures_list if scores_dict[d] < 10)
        nb_haut = sum(1 for d in dims_mesures_list if scores_dict[d] > 90)
        if nb_bas >= 3:
            anomalies.append(anomalie(
                'reponses_extremes',
                'Reponses extremement negatives',
                f"L'employe a repondu de facon tres negative sur {nb_bas} dimensions (scores < 10/100). Cela peut indiquer un biais de reponse ou une situation de detresse severe necessitant une attention immediate."
            ))
        elif nb_haut >= 3:
            anomalies.append(anomalie(
                'reponses_extremes',
                'Reponses extremement positives',
                f"L'employe a repondu de facon tres positive sur {nb_haut} dimensions (scores > 90/100). Cela peut indiquer un biais de desirabilite sociale ou un remplissage non serieux du questionnaire."
            ))

    # ── 2. INCOHERENCES LOGIQUES ──────────────────────────────────────────────
    eng  = scores_dict['engagement']
    sat  = scores_dict['satisfaction']
    str_ = scores_dict['stress']
    fit  = scores_dict['fit_organisation']
    ris  = scores_dict['risque_depart']

    if 'satisfaction' in dims_mesurees and 'risque_depart' in dims_mesurees and sat > 70 and ris > 65:
        anomalies.append(anomalie(
            'incoherence',
            'Contradiction satisfaction / risque de depart',
            f"L'employe declare une satisfaction elevee ({round(sat)}/100) mais presente un risque de depart eleve ({round(ris)}/100). Cette contradiction peut signaler une insatisfaction cachee, une opportunite externe ou une reponse non sincere."
        ))
    if 'engagement' in dims_mesurees and 'stress' in dims_mesurees and eng > 70 and str_ > 80:
        anomalies.append(anomalie(
            'incoherence',
            'Signal burn-out : engagement eleve malgre stress extreme',
            f"L'employe est tres engage ({round(eng)}/100) mais souffre d'un stress extreme ({round(str_)}/100). Ce profil est caracteristique du burn-out : surinvestissement jusqu'a l'epuisement. Intervention urgente recommandee."
        ))
    if 'fit_organisation' in dims_mesurees and 'engagement' in dims_mesurees and fit < 25 and eng > 75:
        anomalies.append(anomalie(
            'incoherence',
            'Contradiction fit organisationnel / engagement',
            f"L'employe est tres engage ({round(eng)}/100) mais ne se reconnait pas du tout dans l'entreprise ({round(fit)}/100). Cela peut indiquer un engagement personnel fort mais un desalignement avec la culture ou les valeurs de l'organisation."
        ))
    if 'satisfaction' in dims_mesurees and 'stress' in dims_mesurees and sat > 75 and str_ > 75:
        anomalies.append(anomalie(
            'incoherence',
            'Contradiction satisfaction / stress critique',
            f"L'employe exprime une satisfaction elevee ({round(sat)}/100) malgre un stress critique ({round(str_)}/100). Ce profil peut masquer une normalisation du stress ou une difficulte a exprimer son mal-etre."
        ))

    # ── 3. ECARTS DE VALEURS (profil instable) ────────────────────────────────
    # Exclure risque_depart si tres bas (employe tres loyal) car c'est un bon signal, pas instable
    dims_pour_ecart = [
        d for d in dims_mesures_list
        if not (d == 'risque_depart' and scores_dict[d] < 20)
    ]
    # Convertir en score bien-etre (haut = bon) uniquement sur les dims retenues
    scores_bienetre = {
        d: (100 - scores_dict[d] if d in ('stress', 'risque_depart') else scores_dict[d])
        for d in dims_pour_ecart
    }
    scores_bienetre_vals = [scores_bienetre[d] for d in dims_pour_ecart]
    if len(scores_bienetre_vals) >= 3:
        ecart = max(scores_bienetre_vals) - min(scores_bienetre_vals)
        dim_max = max(dims_pour_ecart, key=lambda d: scores_bienetre[d])
        dim_min = min(dims_pour_ecart, key=lambda d: scores_bienetre[d])
        autres = [d for d in dims_pour_ecart if d != dim_max and d != dim_min]
        nb_mauvais = sum(1 for d in autres if scores_bienetre[d] < 40)
        nb_bons    = sum(1 for d in autres if scores_bienetre[d] > 60)
        if ecart > 70 and (nb_mauvais >= 1 or nb_bons >= 1):
            anomalies.append(anomalie(
                'ecart_valeurs',
                'Profil tres instable',
                f"Les scores de l'employe varient de facon extreme entre les dimensions : {round(scores_bienetre[dim_max])}/100 en {labels_fr[dim_max]} contre {round(scores_bienetre[dim_min])}/100 en {labels_fr[dim_min]} (ecart de {round(ecart)} pts). Ce profil fragmente necessite une analyse approfondie."
            ))

    # ── 4. PATTERNS PAR DEPARTEMENT ──────────────────────────────────────────
    if scores_dept and len(dims_mesures_list) >= 2:
        dims_ecart_dept = []
        for d in dims_mesures_list:
            moy_dept = scores_dept.get(d)
            if moy_dept is not None:
                diff = scores_dict[d] - moy_dept
                if abs(diff) > 30:
                    signe = '+' if diff > 0 else ''
                    dims_ecart_dept.append(f"{labels_fr[d]} ({signe}{round(diff)} pts vs moy. dept {round(moy_dept)})")
        if dims_ecart_dept:
            anomalies.append(anomalie(
                'ecart_departement',
                'Profil atypique dans son departement',
                f"L'employe se distingue significativement de la moyenne de son departement sur : {', '.join(dims_ecart_dept)}. Cet ecart peut signaler une situation individuelle particuliere a investiguer."
            ))

    # ── 5. LSTM AUTOENCODER ───────────────────────────────────────────────────
    if lstm_model is not None and lstm_config is not None:
        x = torch.tensor([[scores_vec]], dtype=torch.float32).to(DEVICE) / 100.0
        with torch.no_grad():
            output = lstm_model(x)
            erreur = float(torch.mean((output - x) ** 2).cpu())
        if erreur > lstm_config['seuil']:
            x_np   = np.array(scores_vec) / 100.0
            out_np = output.cpu().numpy()[0][0]
            dims_anormales = [
                labels_fr[dims_noms[i]]
                for i in range(len(dims_noms))
                if abs(float(x_np[i]) - float(out_np[i])) > 0.15
                and dims_noms[i] in dims_mesurees
            ]
            if dims_anormales:
                scores_extremes = [d for d in dims_noms if d in dims_mesurees and (scores_dict[d] < 15 or scores_dict[d] > 85)]
                if len(dims_mesurees) >= 2 or not scores_extremes:
                    anomalies.append(anomalie(
                        'lstm_inhabituel',
                        'Profil statistiquement inhabituel',
                        f"Le modele IA (LSTM) a detecte un profil qui s'ecarte significativement des patterns habituels sur : {', '.join(dims_anormales)}. Ce profil merite une attention particuliere de la part des RH."
                    ))

    return anomalies

# ── MATRICE DE RECOMMANDATIONS HYPER-CONCRÈTES ────────────────────────────────
_RECOMMANDATIONS_CONCRETES = {
    # ── RISQUE DÉPART MODÉRÉ (50-65) ──
    'risque_modere_engagement_normal': {
        'rapides': [
            "Programmer un 1:1 avec le manager pour clarifier les opportunités de mobilité interne (délai: 1 semaine)",
            "Proposer un projet transversal de 3-4 mois pour créer une visibilité horizontale dans l'entreprise"
        ],
        'structurelles': [
            "Mettre en place un plan de compétences sur 6 mois avec 2-3 nouvelles compétences ciblées",
            "Envisager une augmentation ponctuelle ou une prime si performance confirmée"
        ],
        'simulation': "Risque de départ passant de 59 à 35 en 4 mois avec mobilité claire"
    },
    'risque_modere_stress_modere': {
        'rapides': [
            "Audit de charge : identifier 2-3 tâches non critiques à déléguer ou supprimer",
            "Ajuster les horaires de meeting (blocage 1 jour/semaine sans réunion)"
        ],
        'structurelles': [
            "Revoir les priorités du poste (matrice effort/impact) : identifier top 5 priorités",
            "Session coaching carrière pour clarifier les 3 prochaines étapes professionnelles"
        ],
        'simulation': "Stress réduit de 10-15 pts, risque départ diminué de 15 pts"
    },
    'risque_modere_satisfaction_faible': {
        'rapides': [
            "Diagnostic spécifique : 1:1 structuré avec checklist (rémunération, autonomie, reconnaissance, sens)",
            "Corriger le point n°1 identifié en réunion d'ici 2 semaines"
        ],
        'structurelles': [
            "Formaliser la reconnaissance mensuelle : point de performance avec feedback explicite",
            "Revoir la rémunération ou les bénéfices si écart vis-à-vis du marché"
        ],
        'simulation': "Satisfaction +20pts en 3 mois = risque départ passant de 59 à 30"
    },
    
    # ── RISQUE DÉPART ÉLEVÉ (65+) ──
    'risque_eleve_general': {
        'rapides': [
            "Retention meeting urgent (manager + RH) : comprendre les vraies raisons du départ envisagé",
            "Proposer concrètement : promo, hausse, projet clé, flex schedule, télétravail (selon profil)"
        ],
        'structurelles': [
            "Plan de rétention personnalisé signé (objectifs, jalons, feedback mensuels)",
            "Offre de formation/certification coûteuse (montrant l'investissement de l'entreprise)"
        ],
        'simulation': "Fenêtre critique : 2-4 semaines pour convaincre, sinon départ probable"
    },
    
    # ── STRESS ÉLEVÉ (70+) ──
    'stress_eleve': {
        'rapides': [
            "Audit immédiat : identifier la source #1 (charge, conflit, manque de clarté, manque de support)",
            "Mesure d'urgence : réduire de 20-30% la charge ou les heures travaillées"
        ],
        'structurelles': [
            "Embauche/renfort temporaire pour 2-3 mois (stagiaire ou freelance sur tâches spécifiques)",
            "Coaching stress: 4-6 séances avec un professionnel (proposé par l'entreprise)"
        ],
        'simulation': "Stress passant de 75+ à 45 en 2-3 mois avec réductions de charge"
    },
    
    # ── ENGAGEMENT FAIBLE (< 40) ──
    'engagement_faible': {
        'rapides': [
            "Clarifier le sens : réunion d'1h pour expliciter la contribution du poste à la stratégie entreprise",
            "Donner 1-2 tâches de haut impact (non routinières) avec autonomie de décision"
        ],
        'structurelles': [
            "Redéfinir les objectifs : moins de tâches, plus de projets motivants",
            "Parcours de mentorat (en tant que mentor ou mentoré selon profil)"
        ],
        'simulation': "Engagement passant de 30 à 60 en 4 mois avec clarté et autonomie"
    },
    
    # ── FIT ORGANISATIONNEL FAIBLE (< 40) ──
    'fit_mauvais': {
        'rapides': [
            "Intégration culturelle accélérée : 1:1 avec 2-3 leaders de l'entreprise pour aligner les valeurs",
            "Participer à 2-3 événements/initiatives d'entreprise (comité, projet transversal)"
        ],
        'structurelles': [
            "Mentorship intensif : mentor senior dédié (1h/mois minimum) pour clarifier la culture",
            "Peut aussi indiquer un mauvais match : explorer un autre poste dans l'entreprise"
        ],
        'simulation': "Fit passant de 25 à 55 en 3-4 mois avec intégration active"
    },
    
    # ── PROFIL EXEMPLAIRE (stress bas + engagement haut) ──
    'exemplaire': {
        'rapides': [
            "Reconnaissance public : mention dans all-hands, email de direction",
            "Proposer un projet de leadership ou innovation avec budget"
        ],
        'structurelles': [
            "Plan de promotion explicite : 6 mois pour passer manager/lead, avec formation dédiée",
            "Augmentation significative + bonus/stock options pour rétention long terme"
        ],
        'simulation': "Engagement maintenu à 85+, rétention assurée avec progression claire"
    },
    
    # ── PROFIL POSITIF ÉQUILIBRÉ ──
    'positif_equilibre': {
        'rapides': [
            "Reconnaissance : point de performance explicite avec feedback positif structuré",
            "Proposer 1 nouvelle responsabilité ou projet au choix de l'employé"
        ],
        'structurelles': [
            "Parcours d'évolution transparent : 2-3 étapes claires pour les 2-3 ans",
            "Budget de formation : 2000€/an pour apprentissage continu"
        ],
        'simulation': "Profil stable, accent sur maintien + progression, risque très faible"
    },
}

def generer_recommandations(scores_affichage, profil_employe=None, historique=None):
    """Génère des recommandations ultra-concrètes basées sur le profil exact."""
    
    eng  = scores_affichage.get('engagement',       50)
    sat  = scores_affichage.get('satisfaction',     50)
    str_ = scores_affichage.get('stress',           50)
    fit  = scores_affichage.get('fit_organisation', 50)
    ris  = scores_affichage.get('risque_depart',    50)
    
    # ── CLASSIFICATION DU PROFIL ──────────────────────────────────────────────
    # Déterminer la clé de recommandation basée sur les scores
    cle_recommandation = None
    
    # Profils critiques en priorité
    if str_ > 75:
        cle_recommandation = 'stress_eleve'
    elif ris > 70:
        cle_recommandation = 'risque_eleve_general'
    elif str_ < 20 and eng > 75:
        cle_recommandation = 'exemplaire'
    elif eng < 35:
        cle_recommandation = 'engagement_faible'
    elif fit < 35:
        cle_recommandation = 'fit_mauvais'
    elif 50 <= ris <= 70:
        # Risque modéré : affiner selon autres dimensions
        if sat < 40:
            cle_recommandation = 'risque_modere_satisfaction_faible'
        elif str_ > 60:
            cle_recommandation = 'risque_modere_stress_modere'
        else:
            cle_recommandation = 'risque_modere_engagement_normal'
    elif eng > 65 and sat > 65 and str_ < 40 and fit > 60:
        cle_recommandation = 'positif_equilibre'
    else:
        cle_recommandation = 'risque_modere_engagement_normal'
    
    print(f"[RECOMMANDATIONS] Profil classé comme : {cle_recommandation}")
    
    # ── RÉCUPÉRER RECOMMANDATIONS DE LA MATRICE ───────────────────────────────
    if cle_recommandation not in _RECOMMANDATIONS_CONCRETES:
        cle_recommandation = 'positif_equilibre'
    
    reco = _RECOMMANDATIONS_CONCRETES[cle_recommandation]
    actions_rapides = reco['rapides'][:]
    actions_structurelles = reco['structurelles'][:]
    simulation = reco['simulation']
    
    # ── ENRICHISSEMENT LLM (si disponible) ────────────────────────────────────
    if _groq:
        try:
            poste      = profil_employe.get('poste', 'employe')      if profil_employe else 'employe'
            contrat    = profil_employe.get('typeContrat', 'CDI')     if profil_employe else 'CDI'
            anciennete = profil_employe.get('anciennete_mois', 0)     if profil_employe else 0
            
            scores_txt = f"Engagement: {round(eng)}, Satisfaction: {round(sat)}, Stress: {round(str_)}, Fit: {round(fit)}, Risque départ: {round(ris)}"
            
            prompt = f"""Tu es un DRH senior. Affine ces 2 actions rapides pour un employé spécifique.

INTERDIT : générique, vague, conseil RH classique.
OBLIGATOIRE : ultra-concret, observable, réaliste pour ce profil exact.

Profil : {poste} | {contrat} | {anciennete} mois | Scores: {scores_txt}

Actions rapides actuelles à affiner:
1. {actions_rapides[0]}
2. {actions_rapides[1]}

Fournis EXACTEMENT:
ACTION_1: [action ultra-concrète semaine 1]
ACTION_2: [action ultra-concrète semaine 2-3]"""

            llm_response = _appeler_llm(prompt)
            
            def extract_action(pattern, text):
                m = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
                if m:
                    action = m.group(1).strip()
                    # Nettoyer les caractères spéciaux
                    action = re.sub(r'^[-•*]\s*', '', action).strip()
                    return action if len(action) > 10 else None
                return None
            
            a1 = extract_action(r'ACTION[_\s]1\s*:\s*(.+?)(?:\n|$)', llm_response)
            a2 = extract_action(r'ACTION[_\s]2\s*:\s*(.+?)(?:\n|$)', llm_response)
            
            if a1:
                actions_rapides[0] = a1
            if a2:
                actions_rapides[1] = a2
                
            print(f"[RECOMMANDATIONS] Actions enrichies par LLM")
        except Exception as e:
            print(f"[RECOMMANDATIONS] LLM enrichissement échoué : {e}")
    
    return actions_rapides, actions_structurelles, simulation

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