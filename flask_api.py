from flask import Flask, request, jsonify , send_file
from flask_cors import CORS
from flask_socketio import SocketIO, emit
from chatbot.pdf_generator import generer_pdf_rh
from datetime import datetime  # ← vérifier que c'est bien importé en haut
# En haut du fichier, ajouter :
import os
import base64
import io
try:
    from pypdf import PdfReader
except ImportError:
    from PyPDF2 import PdfReader

from datetime import datetime
import pickle
import json
import pandas as pd
from scoring_engine import (
    calculer_scores,
    detecter_anomalies,
    generer_recommandations,
    determiner_niveau_risque,
    analyser_nlp_textes,
    DIMS_INVERSES_AFFICHAGE
)
from chatbot.chatbot_engine import repondre, _get_notifications
from chatbot.workflow_engine import detecter_workflow, executer_workflow
from chatbot.voice_handler import audio_vers_texte, texte_vers_audio

# RAG and ML models are initialized by init_models()
# This function can be run either synchronously (default) or in background when
# ASYNC_INIT=1 is set in the environment (used for Render to let the server bind
# the port before heavy model loading to avoid deploy-time timeouts/OOM kills).
app = Flask(__name__)
app.json.ensure_ascii = False
app.json.sort_keys = False
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# ─────────────────────────────────────────────
# Init lazy/configurable des modèles et RAG
# ─────────────────────────────────────────────
model = None
config = None
FEATURES = []
model_ready = False
rag_ready = False


def download_models_if_needed():
    """Télécharge les modèles depuis GitHub Releases si MODEL_BASE_URL est défini
    et que les fichiers n'existent pas localement. Utile pour Render (Free/Starter)
    où l'image Docker ne contient pas les gros fichiers .pkl/.pt.
    """
    base_url = os.environ.get("MODEL_BASE_URL", "").rstrip("/")
    if not base_url:
        return  # Pas de téléchargement nécessaire (local ou image complète)

    import urllib.request

    models_to_fetch = [
        "model.pkl",
        "scoring_models.pkl",
        "sbert_mlp_model.pt",
        "sbert_mlp_config.pkl",
        "isolation_forest.pkl",
        "poids_fusion_par_dimension.pkl",
        "model_config.json",
        "scoring_config.json",
    ]

    for filename in models_to_fetch:
        if not os.path.exists(filename):
            url = f"{base_url}/{filename}"
            print(f"[MODELS] Téléchargement de {filename} depuis {url} ...")
            try:
                urllib.request.urlretrieve(url, filename)
                print(f"[MODELS] ✅ {filename} téléchargé")
            except Exception as e:
                print(f"[MODELS] ❌ Échec téléchargement {filename}: {e}")
        else:
            print(f"[MODELS] ✓ {filename} déjà présent")


def init_models():
    """Initialise le RAG et les modèles ML. Peut être appelé en arrière-plan.
    Définit les flags model_ready et rag_ready pour indiquer l'état.
    """
    global model, config, FEATURES, model_ready, rag_ready

    # Télécharger les modèles si nécessaire (Render avec MODEL_BASE_URL)
    download_models_if_needed()

    # Initialiser RAG
    try:
        from chatbot.rag_engine import init_rag
        try:
            init_rag()
            rag_ready = True
            print("[RAG] Embedder et collection prets")
        except Exception as e:
            print(f"[RAG] Init echouee : {e}")
    except Exception as e:
        print(f"[RAG] Import/init échoué : {e}")

    # Charger le modèle ML
    try:
        with open("model.pkl", "rb") as f:
            model = pickle.load(f)

        with open("model_config.json", "r") as f:
            config = json.load(f)

        FEATURES = config.get("features", []) if config else []
        model_ready = True
        print("✅ Modèle ML chargé")

    except Exception as e:
        print(f"❌ ERREUR chargement modele: {e}")


@app.route('/health', methods=['GET'])
def health():
    """Status endpoint useful for Render health checks and troubleshooting."""
    return jsonify({
        'ready': bool(model_ready and rag_ready),
        'model_ready': bool(model_ready),
        'rag_ready': bool(rag_ready)
    })

# ─────────────────────────────────────────────
# Mapping niveau poste
# ─────────────────────────────────────────────
def map_niveau_poste(value):
    if isinstance(value, str):
        mapping = {
            "junior": 1,
            "intermediaire": 2,
            "intermédiaire": 2,
            "senior": 3,
            "manager": 4,
            "directeur": 5
        }
        return mapping.get(value.lower(), 2)
    try:
        return float(value)
    except:
        return 2

def predict_core(data: dict) -> dict:
    """Logique ML pure - le score reflete directement la confiance du modele."""
    contrat_map = {c: i for i, c in enumerate(config["contrat_classes"])}
    action_map  = {a: i for i, a in enumerate(config["action_classes"])}
    action_raw  = data.get("action", "")
    action_norm = "conge_annuel" if action_raw == "conge_paye" else action_raw

    anciennete_mois  = data.get("anciennete_mois", 12)
    nb_absences      = data.get("nb_absences", 0)
    performance      = data.get("performance", 3)
    taux_objectifs   = data.get("taux_objectifs", 90)
    solde_conges     = min(data.get("solde_conges", 0), 18)
    faute            = 1 if data.get("faute_disciplinaire") else 0

    input_dict = {
        # Features originales
        "anciennete_mois":         anciennete_mois,
        "type_contrat_enc":        contrat_map.get(data.get("type_contrat", "CDI"), 0),
        "nb_absences":             nb_absences,
        "nb_retards":              data.get("nb_retards", 0),
        "jours_absence":           data.get("jours_absence", 0),
        "solde_conges":            solde_conges,
        "performance":             performance,
        "heures_sup":              1 if data.get("heures_sup") else 0,
        "taux_objectifs":          taux_objectifs,
        "faute_disciplinaire":     faute,
        "nb_reclamations_actives": data.get("nb_reclamations_actives", 0),
        "niveau_poste":            map_niveau_poste(data.get("niveau_poste", 2)),
        "action_demandee_enc":     action_map.get(action_norm, action_map.get(action_raw, 0)),
        # Features derivees des regles metier
        "eligible_anciennete":  int(anciennete_mois >= 3 or action_norm == "demission"),
        "eligible_reclamation": int(action_norm != "reclamation_salaire" or anciennete_mois >= 6),
        "eligible_conge":       int(action_norm != "conge_annuel" or solde_conges > 0),
        "eligible_teletravail": int(action_norm != "teletravail" or (performance >= 2 and taux_objectifs >= 50)),
        "eligible_formation":   int(action_norm != "formation" or performance >= 2),
        "sans_faute":           int(faute == 0 or action_norm == "demission"),
        "score_profil":         round((performance / 5.0) * 0.5 + (min(taux_objectifs, 100) / 100.0) * 0.5, 3),
        "score_anciennete":     round(min(anciennete_mois, 120) / 120.0, 3),
        "score_absences":       round(1 - (min(nb_absences, 10) / 10.0), 3),
        "eligible_global":      int(
            (anciennete_mois >= 3 or action_norm == "demission") and
            (action_norm != "reclamation_salaire" or anciennete_mois >= 6) and
            (action_norm != "conge_annuel" or solde_conges > 0) and
            (action_norm != "teletravail" or (performance >= 2 and taux_objectifs >= 50)) and
            (action_norm != "formation" or performance >= 2) and
            (faute == 0 or action_norm == "demission")  # demission toujours autorisee
        ),
    }

    X          = pd.DataFrame([[input_dict.get(f, 0) for f in FEATURES]], columns=FEATURES)
    proba      = model.predict_proba(X)[0]
    prediction = model.predict(X)[0]
    score      = round(float(proba[1]) * 100, 1)

    print(f"Prediction: {prediction} | Score ML pur: {score}%")

    return {
        "autorisation":     int(prediction),
        "scoreIA":          score,
        "recommandationIA": "Accorder" if prediction == 1 else "Refuser",
        "probabilite":      {"accordee": round(float(proba[1]) * 100, 1), "refusee": round(float(proba[0]) * 100, 1)},
        "recommandations":  generate_recommendations(data, prediction, score),
    }

# ─────────────────────────────────────────────
# API PREDICT
# ─────────────────────────────────────────────
@app.route("/predict", methods=["POST"])
def predict():
    try:
        data = request.json
        if model is None or config is None:
            return jsonify({"success": False, "error": "Modèle ML non disponible"}), 500
        result = predict_core(data)
        return jsonify({"success": True, **result})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

# ─────────────────────────────────────────────
# Recommandations
# ─────────────────────────────────────────────
def generate_recommendations(data, prediction, score):
    recs = []
    action = data.get("action", "")
    if action == "conge_paye":
        action = "conge_annuel"

    nb_reclamations = data.get("nb_reclamations_actives", 0)
    jours_absence   = data.get("jours_absence", 0)
    performance     = data.get("performance", 3)
    anciennete      = data.get("anciennete_mois", 0)
    solde           = data.get("solde_conges", 0)

    if prediction == 0:
        if anciennete < 6:
            recs.append("⏳ Ancienneté insuffisante (minimum 6 mois recommandés)")
        if data.get("faute_disciplinaire"):
            recs.append("⚠️ Faute disciplinaire active : régulariser avant toute demande")
        if action == "conge_annuel":
            if solde == 0:
                recs.append("🚫 Solde de congés épuisé (0 jour restant)")
            elif solde < 5:
                recs.append(f"🗓 Solde faible : {solde} jour(s) restant(s)")
        if performance < 3:
            recs.append("📈 Performance insuffisante pour cette demande")
        if not recs:
            recs.append("📋 Contactez le service RH pour plus d'informations")
        return recs

    # Recommandations selon le type d'action
    if action == "demission":
        recs.append("🚪 Démission recevable")
        recs.append("📝 Prévoyez un préavis conformément à votre contrat")
        recs.append("🤝 Planifiez un entretien de départ avec le RH")
        if anciennete > 24:
            recs.append(f"💼 Vérifiez vos droits liés à {anciennete} mois d'ancienneté")

    elif action == "conge_annuel":
        recs.append("✅ Demande de congé recevable")
        recs.append(f"🗓 Solde restant après congé : {solde} jour(s)")
        if solde < 5:
            recs.append("⚠️ Solde faible, planifiez vos prochains congés avec soin")

    elif action == "formation":
        recs.append("✅ Demande de formation recevable")
        recs.append("📚 Rapprochez-vous du RH pour choisir la formation adaptée")
        if performance < 3:
            recs.append("📈 Une formation pourrait améliorer votre performance")

    elif action == "teletravail":
        recs.append("✅ Demande de télétravail recevable")
        recs.append("🏠 Assurez-vous de disposer d'un environnement de travail adéquat")
        if performance >= 4:
            recs.append("🌟 Bonne performance, télétravail bien justifié")

    elif action == "reclamation_salaire":
        recs.append("✅ Réclamation recevable")
        recs.append("💰 Préparez vos justificatifs (fiches de paie, contrat)")
        recs.append("📞 Contactez le service paie pour un suivi rapide")

    else:
        recs.append("✅ Demande recevable")

    # Alertes transversales (quel que soit le type)
    if nb_reclamations > 5:
        recs.append(f"⚠️ {nb_reclamations} réclamation(s) active(s) en attente de résolution")
    if jours_absence > 30:
        recs.append(f"📅 Taux d'absence élevé ({jours_absence} jours cette année)")

    return recs

# ─────────────────────────────────────────────
# API ANALYZE NLP (analyse textes libres par question)
# ─────────────────────────────────────────────
@app.route("/analyze-nlp", methods=["POST"])
def analyze_nlp():
    """
    Reçoit une liste de questions texte avec leurs réponses,
    retourne l'analyse NLP complète (SBERT+MLP+LLM) par question.
    Body: { questions: [{questionId, questionTexte, dimension, reponses: [str]}] }
    """
    try:
        data      = request.json or {}
        questions = data.get('questions', [])
        if not questions:
            return jsonify({'success': False, 'error': 'Aucune question fournie'}), 400

        from scoring_engine import analyser_texte
        import numpy as np

        THEMES_MOTS = {
            'Charge de travail': ['charge', 'surcharge', 'débordé', 'workload', 'trop de travail'],
            'Fatigue':           ['fatigue', 'épuisé', 'fatigué', 'burn', 'vide', 'las'],
            'Heures sup.':       ['heures sup', 'overtime', 'tard', 'week-end', 'nuit'],
            'Management':        ['manager', 'chef', 'direction', 'management'],
            'Équipe':            ['équipe', 'collègue', 'team', 'collaborateur'],
            'Salaire':           ['salaire', 'rémunération', 'paie', 'prime', 'augmentation'],
            'Évolution':         ['évolution', 'carrière', 'promotion', 'perspective'],
            'Ambiance':          ['ambiance', 'atmosphère', 'convivial'],
            'Reconnaissance':    ['reconnaissance', 'valorisé', 'apprécié'],
            'Stress':            ['stress', 'pression', 'anxieux', 'angoisse'],
            'Risque départ':     ['quitter', 'partir', 'démission', 'cherche un autre'],
        }

        resultats = []
        for q in questions:
            qid       = q.get('questionId', '')
            qtexte    = q.get('questionTexte', '')
            dimension = q.get('dimension', 'engagement')
            reponses  = [t.strip() for t in q.get('reponses', []) if t and t.strip()]

            if not reponses:
                continue

            details = []
            scores_vals = []
            for texte in reponses:
                score = analyser_texte(texte, dimension)
                # Classifier sentiment selon le score et la dimension
                if dimension in ('stress', 'risque_depart'):
                    # Pour stress/risque : score élevé = mauvais
                    sentiment = 'negatif' if score >= 65 else ('neutre' if score >= 35 else 'positif')
                else:
                    sentiment = 'positif' if score >= 65 else ('neutre' if score >= 35 else 'negatif')

                texte_lower = texte.lower()
                themes = [t for t, mots in THEMES_MOTS.items() if any(m in texte_lower for m in mots)]

                details.append({'texte': texte, 'sentiment': sentiment, 'score': round(score, 1), 'themes': themes})
                scores_vals.append(score)

            nb      = len(details)
            nb_pos  = sum(1 for d in details if d['sentiment'] == 'positif')
            nb_neu  = sum(1 for d in details if d['sentiment'] == 'neutre')
            nb_neg  = sum(1 for d in details if d['sentiment'] == 'negatif')
            score_moy = round(float(np.mean(scores_vals)), 1)

            tous_themes = []
            for d in details:
                for t in d['themes']:
                    if t not in tous_themes:
                        tous_themes.append(t)

            resultats.append({
                'questionId':    qid,
                'questionTexte': qtexte,
                'dimension':     dimension,
                'nbAnalyses':    nb,
                'scoreMoyen':    score_moy,
                'sentiments': {
                    'positif': round(nb_pos / nb * 100),
                    'neutre':  round(nb_neu  / nb * 100),
                    'negatif': round(nb_neg  / nb * 100),
                },
                'themes':  tous_themes[:6],
                'details': details
            })

        return jsonify({'success': True, 'nlpParQuestion': resultats})

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

# ─────────────────────────────────────────────
# API PREDICT SCORES (Questionnaire)
# ─────────────────────────────────────────────
@app.route("/predict-scores", methods=["POST"])
def predict_scores():
    try:
        data     = request.json
        reponses = data.get("reponses", [])

        if not reponses:
            return jsonify({"success": False, "error": "Aucune réponse fournie"}), 400

        # 1. Calculer les 5 scores via modèles ML
        scores, textes_libres = calculer_scores(reponses, data.get('profil_employe'))

        # 2. Détecter les anomalies en utilisant les scores déjà calculés
        scores_dept = data.get('scores_dept')  # moyennes du département {engagement: x, ...}
        anomalies = detecter_anomalies(reponses, scores, scores_dept)

        # 5. Inverser les scores stress/risque_depart pour l'affichage
        scores_affichage = {
            k: round(100 - v, 1) if k in DIMS_INVERSES_AFFICHAGE else v
            for k, v in scores.items()
        }

        # 3. Générer les recommandations avec les scores AFFICHAGE
        profil_employe = data.get('profil_employe')
        historique     = data.get('historique', [])
        try:
            actions_rapides, actions_structurelles, simulation = generer_recommandations(
                scores_affichage, profil_employe, historique, reponses
            )
        except Exception as e:
            import traceback
            traceback.print_exc()
            actions_rapides       = ["Voir les résultats avec le RH"]
            actions_structurelles = ["Suivi à planifier"]
            simulation            = ""

        # 4. Déterminer le niveau de risque avec les scores AFFICHAGE
        niveau_risque = determiner_niveau_risque(scores_affichage)

        # 6. Analyse NLP par question texte
        nlp_par_question = analyser_nlp_textes(reponses)

        return jsonify({
            "success":              True,
            "scores":               scores_affichage,
            "niveauRisque":         niveau_risque,
            "anomalies":            anomalies,
            "actionsRapides":       actions_rapides,
            "actionsStructurelles": actions_structurelles,
            "simulationImpact":     simulation,
            "nbTexteAnalyses":      len(textes_libres),
            "nlpParQuestion":       nlp_par_question
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500


# ─────────────────────────────────────────────
# CHATBOT
# ─────────────────────────────────────────────

@app.route("/chatbot", methods=["POST"])
def chatbot():
    try:
        data         = request.json
        question     = data.get('question', '').strip()
        historique   = data.get('historique', [])
        role         = data.get('role', 'default')
        data_demande = data.get('data_demande', None)
        user_id      = data.get('user_id', None)

        if not question:
            return jsonify({'success': False, 'error': 'Question vide'}), 400

        # Workflow automatique
        wf = detecter_workflow(question)

        # Continuation workflow conge : si pas de trigger mais historique demandait des dates
        if not wf and historique:
            dernier_bot = next(
                (h['content'] for h in reversed(historique) if h.get('role') == 'assistant'),
                ''
            )
            if isinstance(dernier_bot, str) and 'Date debut' in dernier_bot and 'solde actuel' in dernier_bot:
                import re
                dates = re.findall(r'\d{4}-\d{2}-\d{2}', question)
                if dates:
                    wf = {'nom': 'creer_notifier', 'etapes': ['valider', 'creer', 'notifier', 'confirmer']}
                    if not data_demande:
                        data_demande = {}
                    data_demande['action'] = 'conge_annuel'
                    data_demande['date_debut'] = dates[0]
                    data_demande['date_fin']   = dates[1] if len(dates) >= 2 else dates[0]

        if wf:
            wf_data = data_demande or {}
            if user_id and 'user_id' not in wf_data:
                wf_data['user_id'] = user_id
            # Detecter le type de demande depuis la question si non fourni
            if 'action' not in wf_data:
                from chatbot.chatbot_engine import _detecter_type_demande
                action_detectee = _detecter_type_demande(question)
                if action_detectee:
                    wf_data['action'] = action_detectee
            # Extraire les dates depuis la question si conge_annuel
            if wf_data.get('action') == 'conge_annuel':
                import re
                dates = re.findall(r'\d{4}-\d{2}-\d{2}', question)
                if dates and 'date_debut' not in wf_data:
                    wf_data['date_debut'] = dates[0]
                    wf_data['date_fin']   = dates[1] if len(dates) >= 2 else dates[0]
            reponse = executer_workflow(wf, wf_data)
            return jsonify({'success': True, 'type': 'workflow', 'reponse': reponse})

        reponse = repondre(question, historique, role, user_id)
        return jsonify({'success': True, 'type': 'message', 'reponse': reponse})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# ─────────────────────────────────────────────
# CHATBOT VOCAL
# ─────────────────────────────────────────────
@app.route("/chatbot/voice", methods=["POST"])
def chatbot_voice():
    try:
        audio    = request.files.get('audio')
        role     = request.form.get('role', 'default')
        question = audio_vers_texte(audio) if audio else request.json.get('question', '')

        if not question:
            return jsonify({'success': False, 'error': 'Audio vide'}), 400

        # Réponse texte
        reponse_texte = repondre(question, [], role)

        # Réponse audio
        audio_path = texte_vers_audio(reponse_texte)

        if audio_path and os.path.exists(audio_path):
            with open(audio_path, 'rb') as f:
                audio_b64 = base64.b64encode(f.read()).decode('utf-8')
            os.unlink(audio_path)
        else:
            audio_b64 = None

        return jsonify({
            'success':   True,
            'question':  question,   # ← ce que tu as dit
            'reponse':   reponse_texte,
            'audio_b64': audio_b64,  # ← audio encodé
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500
# ─────────────────────────────────────────────
# WEBSOCKET — chatbot temps réel
# ─────────────────────────────────────────────
@socketio.on('message_chatbot')
def handle_message(data):
    question   = data.get('question', '').strip()
    historique = data.get('historique', [])
    role       = data.get('role', 'default')
    user_id    = data.get('user_id', None)

    if not question:
        emit('reponse_chatbot', {'success': False, 'error': 'Question vide'})
        return

    wf = detecter_workflow(question)
    if wf:
        wf_data = data.get('data_demande') or {}
        if user_id and 'user_id' not in wf_data:
            wf_data['user_id'] = user_id
        if 'action' not in wf_data:
            from chatbot.chatbot_engine import _detecter_type_demande
            action_detectee = _detecter_type_demande(question)
            if action_detectee:
                wf_data['action'] = action_detectee
        # Extraire les dates depuis la question si conge_annuel
        if wf_data.get('action') == 'conge_annuel':
            import re
            dates = re.findall(r'\d{4}-\d{2}-\d{2}', question)
            if len(dates) >= 2 and 'date_debut' not in wf_data:
                wf_data['date_debut'] = dates[0]
                wf_data['date_fin']   = dates[1]
            elif len(dates) == 1 and 'date_debut' not in wf_data:
                wf_data['date_debut'] = dates[0]
        reponse = executer_workflow(wf, wf_data)
        emit('reponse_chatbot', {'success': True, 'type': 'workflow', 'reponse': reponse})
        return

    reponse = repondre(question, historique, role, user_id)
    emit('reponse_chatbot', {'success': True, 'type': 'message', 'reponse': reponse})

# ─────────────────────────────────────────────
# WEBSOCKET — notifications push
# ─────────────────────────────────────────────
@socketio.on('subscribe_notifications')
def handle_subscribe(data):
    alertes = _get_notifications()
    emit('notification_push', {'alertes': alertes})

# ─────────────────────────────────────────────
# CHATBOT RÉSUMÉ RH
# ─────────────────────────────────────────────
@app.route("/chatbot/resume-rh", methods=["GET"])
def resume_rh():
    from chatbot.chatbot_engine import _db
    try:
        nb       = _db.employees.count_documents({})
        agg      = list(_db.reponses.aggregate([{'$group': {'_id': None,
            'sat':  {'$avg': '$scores.satisfaction'},
            'perf': {'$avg': '$scores.engagement'},
        }}]))
        sc       = agg[0] if agg else {}
        nb_eleve = _db.reponses.count_documents({'niveauRisque': 'eleve'})
        return jsonify({
            'success': True,
            'nbEmployes':      nb,
            'satisfactionMoy': round(sc.get('sat',  0), 1),
            'stressEleve':     nb_eleve,
            'risqueEleve':     nb_eleve,
            'performanceMoy':  round(sc.get('perf', 0), 1)
        })
    except Exception as e:
        return jsonify({'success': False}), 500

# ─────────────────────────────────────────────
# CHATBOT NOTIFICATIONS
# ─────────────────────────────────────────────
@app.route("/chatbot/notifications", methods=["GET"])
def chatbot_notifications():
    try:
        return jsonify({'success': True, 'alertes': _get_notifications()})
    except Exception as e:
        return jsonify({'success': False, 'alertes': ''}), 500

# ─────────────────────────────────────────────
# CHATBOT VISION — analyse capture d'écran dashboard
# ─────────────────────────────────────────────
@app.route("/chatbot/vision", methods=["POST"])
def chatbot_vision():
    try:
        data      = request.json or {}
        image_b64 = data.get('image_b64', '')
        question  = data.get('question', 'Explique ce graphique RH.')

        if not image_b64:
            return jsonify({'success': False, 'error': 'Image manquante'}), 400

        if ',' in image_b64:
            header, image_b64 = image_b64.split(',', 1)
            mime = header.split(':')[1].split(';')[0] if ':' in header else 'image/png'
        else:
            mime = 'image/png'

        from google import genai
        from google.genai import types
        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

        system = (
            "Tu es un assistant RH qui interprète des graphiques issus d'enquêtes AiForms. "
            "REGLES PAR TYPE DE QUESTION : "
            "1. ECHELLE (/100) : engagement/satisfaction/fit élevé=bon. stress/risque_depart élevé=mauvais. Seuils : vert>=65, orange 40-64, rouge<40. "
            "2. OUI_NON : NE PAS appliquer rouge/orange/vert automatiquement. "
            "   Le sens dépend du champ interpretation fourni : "
            "   positif_si_haut=taux oui élevé est bon, positif_si_bas=taux non élevé est bon, neutre_sans_contexte=croiser avec autres métriques avant de conclure. "
            "   Si interpretation absente : décris les proportions sans conclure sur bon/mauvais. "
            "3. TEXTE_LIBRE : décris les thèmes et sentiments visibles, ne réinvente pas les réponses. "
            "REGLE ABSOLUE : si une métrique affiche tiret ou est absente, dis qu elle n est PAS mesurée. N invente JAMAIS une valeur manquante. "
            "Cite les chiffres EXACTS visibles sans arrondir. "
            "Réponds en français, concis et actionnable."
        )

        contents = [
            types.Part.from_bytes(data=base64.b64decode(image_b64), mime_type=mime),
            f"{system}\n\nQuestion : {question}"
        ]
        for model_name in ['gemini-3.5-flash', 'gemini-3.1-flash-image', 'gemini-3.1-flash-lite-image']:
            try:
                response = client.models.generate_content(model=model_name, contents=contents)
                return jsonify({'success': True, 'reponse': response.text})
            except Exception:
                continue
        return jsonify({'success': False, 'error': 'Tous les modèles vision sont indisponibles, réessayez dans quelques secondes.'}), 503

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500





@app.route("/chatbot/pdf-explain", methods=["POST"])
def chatbot_pdf_explain():
    try:
        data      = request.json or {}
        pdf_b64   = data.get('pdf_b64', '')
        question  = data.get('question', 'Explique ce rapport RH.')

        if not pdf_b64:
            return jsonify({'success': False, 'error': 'PDF manquant'}), 400

        if ',' in pdf_b64:
            _, pdf_b64 = pdf_b64.split(',', 1)

        pdf_bytes = base64.b64decode(pdf_b64)
        reader    = PdfReader(io.BytesIO(pdf_bytes))
        texte_pdf = '\n'.join(page.extract_text() or '' for page in reader.pages)
        texte_pdf = texte_pdf[:12000]

        if not texte_pdf.strip():
            return jsonify({'success': False, 'error': 'Impossible d\'extraire le texte du PDF.'}), 400

        from google import genai
        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

        prompt = (
            "Tu es un assistant RH expert. Voici le contenu d'un rapport RH extrait d'un PDF AiForms.\n"
            "Réponds en français, de façon concise et actionnables.\n"
            "RÈGLES : cite les chiffres exacts, ne réinvente pas de données manquantes, "
            "identifie les points critiques (rouge/orange) et les points positifs (vert).\n\n"
            f"--- CONTENU DU PDF ---\n{texte_pdf}\n--- FIN ---\n\n"
            f"Question : {question}"
        )

        for model_name in ['gemini-3.5-flash', 'gemini-flash-latest']:
            try:
                response = client.models.generate_content(model=model_name, contents=[prompt])
                return jsonify({'success': True, 'reponse': response.text})
            except Exception:
                continue

        return jsonify({'success': False, 'error': 'Service Gemini indisponible.'}), 503

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route("/chatbot/rapport-pdf", methods=["POST"])
def rapport_pdf():
    try:
        data         = request.json or {}
        type_rapport = data.get('type', 'global')

        filtres = {
            'global':      None,
            'risque':      {'niveauRisque': 'eleve'},
            'stress':      {'scores.stress': {'$gte': 60}},
            'performance': None,
        }

        filtre   = filtres.get(type_rapport, None)
        pdf_path = generer_pdf_rh(type_rapport, filtre)

        if not pdf_path or not os.path.exists(pdf_path):
            return jsonify({'success': False, 'error': 'PDF non généré'}), 500

        nom = f"rapport_{type_rapport}_{datetime.now().strftime('%Y%m%d')}.pdf"

        response = send_file(
            pdf_path,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=nom
        )
        response.headers['Access-Control-Allow-Origin']      = '*'
        response.headers['Access-Control-Expose-Headers']    = 'Content-Disposition'
        return response

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

# ─────────────────────────────────────────────
# RUN
# ─────────────────────────────────────────────
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))

    # Contrôle si l'init doit être asynchrone (utile en production/Render)
    async_init = os.environ.get("ASYNC_INIT", "0") == "1"

    if async_init:
        import threading
        t = threading.Thread(target=init_models, daemon=True)
        t.start()
        print("[INIT] Lancement de init_models() en arrière-plan (ASYNC_INIT=1)")
    else:
        # Comportement par défaut : init synchrones (conserve l'expérience locale actuelle)
        init_models()

    socketio.run(
        app,
        host="0.0.0.0",
        port=port,
        debug=False,
        allow_unsafe_werkzeug=True,
        use_reloader=False
    )
