from flask import Flask, request, jsonify , send_file
from flask_cors import CORS
from flask_socketio import SocketIO, emit
from chatbot.pdf_generator import generer_pdf_rh
from datetime import datetime  # ← vérifier que c'est bien importé en haut
# En haut du fichier, ajouter :
import os
import base64

from datetime import datetime
import pickle
import json
import pandas as pd
from scoring_engine import (
    calculer_scores,
    detecter_anomalies,
    generer_recommandations,
    determiner_niveau_risque,
    DIMS_INVERSES_AFFICHAGE
)
from chatbot.chatbot_engine import repondre, _get_notifications
from chatbot.workflow_engine import detecter_workflow, executer_workflow
from chatbot.voice_handler import audio_vers_texte, texte_vers_audio

# ─── Initialisation RAG au démarrage Flask (une seule fois) ──────────────────
try:
    from chatbot.rag_engine import init_rag
    init_rag()
    print("[RAG] Embedder et collection prets")
except Exception as e:
    print(f"[RAG] Init Flask echouee : {e}")

app = Flask(__name__)
app.json.ensure_ascii = False
app.json.sort_keys = False
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# ─────────────────────────────────────────────
# Charger le modèle
# ─────────────────────────────────────────────
model = None
config = None

try:
    with open("model.pkl", "rb") as f:
        model = pickle.load(f)

    with open("model_config.json", "r") as f:
        config = json.load(f)

    print("✅ Modèle ML chargé")

except Exception as e:
    print(f"❌ ERREUR: {e}")

FEATURES = config["features"] if config else []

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
    """Logique ML commune utilisee par /predict et le workflow chatbot."""
    contrat_map = {c: i for i, c in enumerate(config["contrat_classes"])}
    action_map  = {a: i for i, a in enumerate(config["action_classes"])}
    action_raw  = data.get("action", "")
    action_norm = "conge_annuel" if action_raw == "conge_paye" else action_raw

    input_dict = {
        "anciennete_mois":         data.get("anciennete_mois", 12),
        "type_contrat_enc":        contrat_map.get(data.get("type_contrat", "CDI"), 0),
        "nb_absences":             data.get("nb_absences", 0),
        "nb_retards":              data.get("nb_retards", 0),
        "jours_absence":           data.get("jours_absence", 0),
        "solde_conges":            data.get("solde_conges", 0),
        "performance":             data.get("performance", 3),
        "heures_sup":              1 if data.get("heures_sup") else 0,
        "taux_objectifs":          data.get("taux_objectifs", 90),
        "faute_disciplinaire":     1 if data.get("faute_disciplinaire") else 0,
        "nb_reclamations_actives": data.get("nb_reclamations_actives", 0),
        "niveau_poste":            map_niveau_poste(data.get("niveau_poste", 2)),
        "action_demandee_enc":     action_map.get(action_norm, action_map.get(action_raw, 0)),
    }

    X          = pd.DataFrame([[input_dict.get(f, 0) for f in FEATURES]], columns=FEATURES)
    proba      = model.predict_proba(X)[0]
    prediction = model.predict(X)[0]
    score      = round(float(proba[1]) * 100, 1)

    anciennete     = input_dict["anciennete_mois"]
    faute          = input_dict["faute_disciplinaire"]
    solde_conges   = input_dict["solde_conges"]
    jours_demandes = data.get("jours_demandes", data.get("joursDemandesConge", 0))

    if anciennete == 0:
        prediction = 0; score = 0.0
    elif faute == 1:
        prediction = 0; score = 0.0
    elif action_raw in ["conge_annuel", "conge_paye"] and solde_conges == 0:
        prediction = 0; score = 0.0
    elif action_raw in ["conge_annuel", "conge_paye"] and jours_demandes > 0 and solde_conges >= jours_demandes and faute == 0:
        prediction = 1; score = max(score, 70.0)

    print(f"🤖 Prédiction en cours...")
    print(f"📊 Résultat: {prediction} | Score: {score}%")
    print(f"📋 Payload reçu: action={action_raw} | anciennete={input_dict['anciennete_mois']} | perf={input_dict['performance']} | niveau_poste={input_dict['niveau_poste']} | contrat={input_dict['type_contrat_enc']}")
    print(f"📋 Détail complet: {input_dict}")

    return {
        "autorisation":      int(prediction),
        "scoreIA":           score,
        "recommandationIA":  "Accorder" if prediction == 1 else "Refuser",
        "probabilite":       {"accordee": round(float(proba[1]) * 100, 1), "refusee": round(float(proba[0]) * 100, 1)},
        "recommandations":   generate_recommendations(data, prediction, score),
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

        return jsonify({
            "success":              True,
            "scores":               scores_affichage,
            "niveauRisque":         niveau_risque,
            "anomalies":            anomalies,
            "actionsRapides":       actions_rapides,
            "actionsStructurelles": actions_structurelles,
            "simulationImpact":     simulation,
            "nbTexteAnalyses":      len(textes_libres)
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
# HEALTH CHECK
# ─────────────────────────────────────────────
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status":       "ok",
        "model_loaded": model is not None,
        "accuracy":     config.get("accuracy", "N/A") if config else "N/A",
        "features":     ["chatbot", "voice", "websocket", "workflow"]
    })


@app.route("/chatbot/notifications", methods=["GET"])
def chatbot_notifications():
    try:
        alertes = _get_notifications()
        return jsonify({'success': True, 'alertes': alertes})
    except Exception as e:
        return jsonify({'success': False, 'alertes': ''}), 500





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
    socketio.run(
        app, 
        host="127.0.0.1", 
        port=5000, 
        debug=False,
        allow_unsafe_werkzeug=True,
        use_reloader=False
    )
