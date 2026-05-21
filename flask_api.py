from flask import Flask, request, jsonify
from flask_cors import CORS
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
from chatbot.chatbot_engine import repondre

app = Flask(__name__)
app.json.ensure_ascii = False
app.json.sort_keys = False
CORS(app)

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

# ─────────────────────────────────────────────
# API PREDICT
# ─────────────────────────────────────────────
@app.route("/predict", methods=["POST"])
def predict():
    try:
        data = request.json

        if model is None or config is None:
            return jsonify({
                "success": False,
                "error": "Modèle ML non disponible"
            }), 500

        print("🤖 Prédiction en cours...")

        contrat_map = {c: i for i, c in enumerate(config["contrat_classes"])}
        action_map = {a: i for i, a in enumerate(config["action_classes"])}

        # Normaliser l'action : conge_paye -> conge_annuel
        action_raw = data.get("action", "")
        action_normalized = "conge_annuel" if action_raw == "conge_paye" else action_raw

        input_dict = {
            "anciennete_mois": data.get("anciennete_mois", 12),
            "type_contrat_enc": contrat_map.get(data.get("type_contrat", "CDI"), 0),
            "nb_absences": data.get("nb_absences", 0),
            "nb_retards": data.get("nb_retards", 0),
            "jours_absence": data.get("jours_absence", 0),
            "solde_conges": data.get("solde_conges", 0),
            "performance": data.get("performance", 3),
            "heures_sup": 1 if data.get("heures_sup") else 0,
            "taux_objectifs": data.get("taux_objectifs", 90),
            "faute_disciplinaire": 1 if data.get("faute_disciplinaire") else 0,
            "nb_reclamations_actives": data.get("nb_reclamations_actives", 0),
            "niveau_poste": map_niveau_poste(data.get("niveau_poste", 2)),
            "action_demandee_enc": action_map.get(action_normalized, action_map.get(action_raw, 0))
        }

        X = pd.DataFrame(
            [[input_dict.get(f, 0) for f in FEATURES]],
            columns=FEATURES
        )

        proba = model.predict_proba(X)[0]
        prediction = model.predict(X)[0]
        score = round(float(proba[1]) * 100, 1)

        # ── Logique métier RH (override le modèle si nécessaire) ──────────────
        action = data.get("action", "")
        anciennete     = input_dict["anciennete_mois"]
        nb_absences    = input_dict["nb_absences"]
        nb_retards     = input_dict["nb_retards"]
        faute          = input_dict["faute_disciplinaire"]
        performance    = input_dict["performance"]
        solde_conges   = input_dict["solde_conges"]
        taux_objectifs = input_dict["taux_objectifs"]

        # Règles de REFUS obligatoires
        if anciennete == 0:
            prediction = 0
            score = 0.0
        elif faute == 1:
            prediction = 0
            score = min(score, 30.0)
        elif anciennete < 3 and action not in ["demission"]:
            prediction = 0
            score = min(score, 25.0)
        elif anciennete < 6 and action == "reclamation_salaire":
            prediction = 0
            score = min(score, 30.0)
        elif nb_absences > 5 and anciennete < 6:
            prediction = 0
            score = min(score, 35.0)
        elif performance < 2 and anciennete < 6:
            prediction = 0
            score = min(score, 30.0)
        elif action in ["conge_annuel", "conge_paye"] and solde_conges == 0:
            prediction = 0
            score = 0.0
        elif action == "teletravail" and (performance < 2 or taux_objectifs < 50):
            prediction = 0
            score = min(score, 35.0)
        elif action == "formation" and performance < 2:
            prediction = 0
            score = min(score, 30.0)
        # Règles d'ACCEPTATION obligatoires
        elif action == "demission" and faute == 0:
            prediction = 1
            score = max(score, 70.0)

        print(f"📊 Résultat: {prediction} | Score: {score}%")

        result = {
            "success": True,
            "autorisation": int(prediction),
            "scoreIA": score,
            "recommandationIA": "Accorder" if prediction == 1 else "Refuser",
            "probabilite": {
                "refusee": round(float(proba[0]) * 100, 1),
                "accordee": round(float(proba[1]) * 100, 1)
            },
            "recommandations": generate_recommendations(data, prediction, score)
        }

        return jsonify(result)

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

# ─────────────────────────────────────────────
# Recommandations
# ─────────────────────────────────────────────
def generate_recommendations(data, prediction, score):
    recs = []
    action_raw = data.get("action", "")
    action = "conge_annuel" if action_raw == "conge_paye" else action_raw

    if prediction == 0:
        if data.get("nb_absences", 0) > 5:
            recs.append("⚠️ Réduire les absences")

        if data.get("performance", 3) < 3:
            recs.append("📈 Améliorer performance")

        if data.get("anciennete_mois", 0) < 6:
            recs.append("⏳ Attendre 6 mois d'ancienneté")

        if data.get("solde_conges", 0) < 5 and action == "conge_annuel":
            recs.append("🗓️ Pas assez de congés")

        if not recs:
            recs.append("📋 Voir RH")

    else:
        recs.append("✅ Demande valide")

        if score >= 80:
            recs.append("🌟 Excellent profil")
        elif score >= 60:
            recs.append("👍 Bon profil")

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
        data       = request.json
        question   = data.get('question', '').strip()
        historique = data.get('historique', [])

        if not question:
            return jsonify({'success': False, 'error': 'Question vide'}), 400

        reponse = repondre(question, historique)
        return jsonify({'success': True, 'reponse': reponse})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ─────────────────────────────────────────────
# HEALTH CHECK
# ─────────────────────────────────────────────
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "model_loaded": model is not None,
        "accuracy": config.get("accuracy", "N/A") if config else "N/A"
    })

# ─────────────────────────────────────────────
# RUN
# ─────────────────────────────────────────────
if __name__ == "__main__":
    app.run(port=5000, debug=False)
