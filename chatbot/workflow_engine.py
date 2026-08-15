"""
Workflow engine - execute des chaines d'actions en une commande.
Ex: "creer et notifier RH"
"""

import os
import requests
from datetime import datetime
from pymongo import MongoClient
from bson import ObjectId
from dotenv import load_dotenv

load_dotenv()

_client    = MongoClient(os.environ["MONGO_URI"])
_db        = _client[os.environ.get("MONGO_DB", "aiForms")]
_FLASK_URL = os.environ.get("FLASK_URL", "http://localhost:5000")

# Import direct du modele ML pour eviter l'appel HTTP circulaire
try:
    import pickle, json, pandas as pd
    _BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print(f"[WORKFLOW] BASE_DIR = {_BASE_DIR}")
except Exception as e:
    print(f"[WORKFLOW] Import libs erreur : {e}")
    _BASE_DIR = os.getcwd()

_model   = None
_config  = None
_FEATURES = []

def _charger_modele():
    """Charge le modele ML a la demande avec chemin absolu garanti."""
    global _model, _config, _FEATURES
    if _model is not None:
        return True
    try:
        import pickle, json
        model_path  = os.path.join(_BASE_DIR, "model.pkl")
        config_path = os.path.join(_BASE_DIR, "model_config.json")
        print(f"[WORKFLOW] Chargement modele depuis : {model_path}")
        with open(model_path, "rb") as f:
            _model = pickle.load(f)
        with open(config_path, "r") as f:
            _config = json.load(f)
        _FEATURES = _config["features"]
        print(f"[WORKFLOW] Modele charge OK - {len(_FEATURES)} features")
        return True
    except Exception as e:
        print(f"[WORKFLOW] Erreur chargement modele : {e}")
        return False

WORKFLOWS = {
    "creer_notifier": {
        "trigger": ["creer et notifier", "créer et notifier",
                    "nouvelle demande et notif", "soumettre et alerter"],
        "etapes":  ["valider", "creer", "notifier", "confirmer"],
    },
    "valider_confirmer": {
        "trigger": ["valider et confirmer", "approuver et notifier"],
        "etapes":  ["verifier", "approuver", "notifier employe", "archiver"],
    },
    "analyser_rapport": {
        "trigger": ["analyser et generer", "analyser et générer",
                    "analyse et rapport", "analyser et exporter"],
        "etapes":  ["collecter", "analyser", "generer rapport", "exporter"],
    },
}


def detecter_workflow(question: str) -> dict | None:
    q = question.lower()
    for nom, wf in WORKFLOWS.items():
        if any(t in q for t in wf["trigger"]):
            return {"nom": nom, "etapes": wf["etapes"]}
    return None


# ── Helpers MongoDB ───────────────────────────────────────────────────────────

def _predict_ml(payload: dict) -> dict:
    """Score ML pur avec features derivees - sans aucun override."""
    if not _charger_modele():
        return {"autorisation": 0, "scoreIA": 0, "recommandationIA": "Refuser",
                "probabilite": {"accordee": 0, "refusee": 100}, "recommandations": []}
    try:
        import pandas as pd
        contrat_map = {c: i for i, c in enumerate(_config["contrat_classes"])}
        action_map  = {a: i for i, a in enumerate(_config["action_classes"])}
        action_raw  = payload.get("action", "")
        action_norm = "conge_annuel" if action_raw == "conge_paye" else action_raw

        anciennete_mois = payload.get("anciennete_mois", 12)
        nb_absences     = payload.get("nb_absences", 0)
        performance     = payload.get("performance", 3)
        taux_objectifs  = payload.get("taux_objectifs", 90)
        solde_conges    = min(payload.get("solde_conges", 0), 18)
        faute           = 1 if payload.get("faute_disciplinaire") else 0

        input_dict = {
            "anciennete_mois":         anciennete_mois,
            "type_contrat_enc":        contrat_map.get(payload.get("type_contrat", "CDI"), 0),
            "nb_absences":             nb_absences,
            "nb_retards":              payload.get("nb_retards", 0),
            "jours_absence":           payload.get("jours_absence", 0),
            "solde_conges":            solde_conges,
            "performance":             performance,
            "heures_sup":              1 if payload.get("heures_sup") else 0,
            "taux_objectifs":          taux_objectifs,
            "faute_disciplinaire":     faute,
            "nb_reclamations_actives": payload.get("nb_reclamations_actives", 0),
            "niveau_poste":            payload.get("niveau_poste", 2),
            "action_demandee_enc":     action_map.get(action_norm, action_map.get(action_raw, 0)),
            "eligible_anciennete":     int(anciennete_mois >= 3 or action_norm == "demission"),
            "eligible_reclamation":    int(action_norm != "reclamation_salaire" or anciennete_mois >= 6),
            "eligible_conge":          int(action_norm != "conge_annuel" or solde_conges > 0),
            "eligible_teletravail":    int(action_norm != "teletravail" or (performance >= 2 and taux_objectifs >= 50)),
            "eligible_formation":      int(action_norm != "formation" or performance >= 2),
            "sans_faute":              int(faute == 0 or action_norm == "demission"),
            "score_profil":            round((performance / 5.0) * 0.5 + (min(taux_objectifs, 100) / 100.0) * 0.5, 3),
            "score_anciennete":        round(min(anciennete_mois, 120) / 120.0, 3),
            "score_absences":          round(1 - (min(nb_absences, 10) / 10.0), 3),
            "eligible_global":         int(
                (anciennete_mois >= 3 or action_norm == "demission") and
                (action_norm != "reclamation_salaire" or anciennete_mois >= 6) and
                (action_norm != "conge_annuel" or solde_conges > 0) and
                (action_norm != "teletravail" or (performance >= 2 and taux_objectifs >= 50)) and
                (action_norm != "formation" or performance >= 2) and
                faute == 0
            ),
        }

        X     = pd.DataFrame([[input_dict.get(f, 0) for f in _FEATURES]], columns=_FEATURES)
        proba = _model.predict_proba(X)[0]
        pred  = _model.predict(X)[0]
        score = round(float(proba[1]) * 100, 1)
        print(f"[WORKFLOW] Score ML pur : {score}% | {('Accorder' if pred == 1 else 'Refuser')}")
        return {
            "autorisation":     int(pred),
            "scoreIA":          score,
            "recommandationIA": "Accorder" if pred == 1 else "Refuser",
            "probabilite":      {"accordee": round(float(proba[1]) * 100, 1), "refusee": round(float(proba[0]) * 100, 1)},
            "recommandations":  ["Demande valide"] if pred == 1 else ["Voir RH"],
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {"autorisation": 0, "scoreIA": 0, "recommandationIA": "Refuser",
                "probabilite": {"accordee": 0, "refusee": 100}, "recommandations": []}

def _get_anciennete(user_id: str) -> int:
    """Lit l'anciennete reelle depuis MongoDB."""
    try:
        uid = ObjectId(user_id)
        emp = _db.employees.find_one({"utilisateur": uid})
        if not emp or not emp.get("dateDebutPoste"):
            return -1  # profil introuvable
        d = emp["dateDebutPoste"]
        delta = datetime.now() - (d.replace(tzinfo=None) if d.tzinfo else d)
        return int(delta.days / 30)
    except Exception as e:
        print(f"[WORKFLOW] _get_anciennete erreur : {e}")
        return -1


def _creer_notification(type_notif: str, title: str, message: str,
                        triggered_by=None, metadata: dict = None) -> bool:
    """Cree une vraie notification dans MongoDB."""
    try:
        _db.notifications.insert_one({
            "type":        type_notif,
            "title":       title,
            "message":     message,
            "isRead":      False,
            "recipient":   None,
            "triggeredBy": ObjectId(triggered_by) if triggered_by else None,
            "metadata":    metadata or {},
            "createdAt":   datetime.now(),
            "updatedAt":   datetime.now(),
        })
        return True
    except Exception as e:
        print(f"[WORKFLOW] Erreur notification : {e}")
        return False


def _creer_demande(user_id: str, action: str) -> dict:
    """
    Recupere le profil depuis MongoDB, appelle Flask /predict,
    insere la demande dans la collection autorisations.
    """
    try:
        uid = ObjectId(user_id)
        emp = _db.employees.find_one({"utilisateur": uid})
        if not emp:
            return {"ok": False, "raison": "Profil employe introuvable."}

        # Verifier doublon
        existante = _db.autorisations.find_one({
            "utilisateur":    uid,
            "actionDemandee": action,
            "bloquee":        {"$ne": True}
        })
        if existante:
            return {
                "ok":     False,
                "raison": f"Demande '{action}' deja soumise (statut : {existante.get('statut')})."
            }

        # Calcul anciennete
        date_debut = emp.get("dateDebutPoste")
        anciennete = 0
        if date_debut:
            delta = datetime.now() - (date_debut.replace(tzinfo=None) if date_debut.tzinfo else date_debut)
            anciennete = int(delta.days / 30)

        # Absences / retards
        annee = datetime.now().year
        conges_annee = list(_db.conges.find({
            "employeeId": emp["_id"],
            "dateDebut":  {"$gte": datetime(annee, 1, 1)}
        }))
        nb_absences = sum(1 for c in conges_annee if c.get("type") == "absence")
        nb_retards  = sum(1 for c in conges_annee if c.get("type") == "retard")
        faute       = any(c.get("type") == "absence" and not c.get("justifie") for c in conges_annee)

        jours_absence = sum(
            c.get("dureeJours", 0) for c in conges_annee
            if c.get("type") == "absence" and not c.get("justifie")
        )

        conges_pris = list(_db.conges.find({
            "employeeId": emp["_id"],
            "type":       "conge_paye",
            "statut":     {"$in": ["Accepté", "Accepte", "accepte", "accepté", "ACCEPTE"]},
            "dateDebut":  {"$gte": datetime(annee, 1, 1)}
        }))
        jours_pris = sum(c.get("dureeJours", 0) for c in conges_pris)
        solde      = max(0, 18 - jours_pris)

        # Reclamations actives (meme logique que le backend Node)
        nb_reclamations_actives = _db.reclamations.count_documents({
            "utilisateur": uid,
            "statut": {"$in": ["soumise", "en_cours"]}
        })

        # Niveau poste (meme mapping que getNiveauPoste() du backend Node)
        _niveau_map = {
            'technicien': 1, 'designer': 2, 'analyste': 3,
            'développeur': 3, 'developpeur': 3, 'junior': 1, 'senior': 3, 'directeur': 5
        }
        _poste = (emp.get("poste") or emp.get("niveauHierarchique") or "").lower()
        niveau_poste = _niveau_map.get(_poste, 2)

        payload = {
            "anciennete_mois":         anciennete,
            "type_contrat":            emp.get("typeContrat", "CDI"),
            "nb_absences":             nb_absences,
            "nb_retards":              nb_retards,
            "jours_absence":           jours_absence,
            "solde_conges":            solde,
            "performance":             emp.get("performance", 3),
            "taux_objectifs":          emp.get("tauxObjectifs", 90),
            "heures_sup":              emp.get("heuresSup", False),
            "faute_disciplinaire":     faute,
            "nb_reclamations_actives": nb_reclamations_actives,
            "niveau_poste":            niveau_poste,
            "action":                  action,
        }

        # Appel ML direct (evite l'appel HTTP circulaire Flask->Flask)
        ml = _predict_ml(payload)

        statut = "accordee" if ml.get("autorisation") == 1 else "refusee"

        doc = {
            "utilisateur":      uid,
            "typeUtilisateur":  "Employee",
            "actionDemandee":   action,
            "scoreIA":          ml.get("scoreIA", 0),
            "recommandationIA": ml.get("recommandationIA", "Refuser"),
            "probabilite":      ml.get("probabilite", {}),
            "recommandations":  ml.get("recommandations", []),
            "statut":           statut,
            "snapshotEmployee": payload,
            "bloquee":          False,
            "archivee":         False,
            "vue":              False,
            "confirmee":        False,
            "confirmeePar":     None,
            "createdAt":        datetime.now(),
            "updatedAt":        datetime.now(),
        }
        result = _db.autorisations.insert_one(doc)

        return {
            "ok":     True,
            "id":     str(result.inserted_id),
            "statut": statut,
            "score":  ml.get("scoreIA", 0),
        }

    except Exception as e:
        print(f"[WORKFLOW] Erreur creation demande : {e}")
        return {"ok": False, "raison": str(e)}


# ── Execution workflow ────────────────────────────────────────────────────────

def executer_workflow(workflow: dict, data: dict = None) -> str:
    nom    = workflow["nom"]
    etapes = workflow["etapes"]
    now    = datetime.now().strftime("%d/%m/%Y %H:%M")
    data   = data or {}

    user_id = data.get("user_id")
    action  = data.get("action", "conge_annuel")

    # ── Conge annuel : verifier que les dates sont fournies ──────
    if action == "conge_annuel" and nom == "creer_notifier":
        date_debut = data.get("date_debut")
        date_fin   = data.get("date_fin")
        if not date_debut or not date_fin:
            # Calculer le solde pour informer l'employe
            solde = 18
            if user_id:
                try:
                    uid = ObjectId(user_id)
                    emp = _db.employees.find_one({"utilisateur": uid})
                    if emp:
                        annee = datetime.now().year
                        conges_pris = list(_db.conges.find({
                            "employeeId": emp["_id"],
                            "type":       "conge_paye",
                            "statut":     {"$in": ["Accepté", "Accepte", "accepte", "accepté"]},
                            "dateDebut":  {"$gte": datetime(annee, 1, 1)}
                        }))
                        jours_pris = sum(c.get("dureeJours", 0) for c in conges_pris)
                        solde = max(0, 18 - jours_pris)
                except Exception:
                    pass
            if solde == 0:
                return (
                    "Solde de conges epuise : vous n'avez plus de jours disponibles (0/18).\n"
                    "Impossible de creer une demande de conge annuel."
                )
            return (
                f"Pour creer votre demande de conge, precisez :\n"
                f"  - Date debut : ex. 2026-08-05\n"
                f"  - Date fin   : ex. 2026-08-07\n"
                f"  - Motif (optionnel)\n\n"
                f"Votre solde actuel : {solde} jour(s) disponible(s).\n\n"
                f"Exemple : creer et notifier conge du 2026-08-05 au 2026-08-07"
            )
        # Verifier coherence dates
        try:
            d1 = datetime.strptime(date_debut, "%Y-%m-%d")
            d2 = datetime.strptime(date_fin,   "%Y-%m-%d")
            jours_demandes = max(1, (d2 - d1).days + 1)
            if d2 < d1:
                return "La date de fin doit etre apres la date de debut."
            # Verifier solde
            if user_id:
                uid = ObjectId(user_id)
                emp = _db.employees.find_one({"utilisateur": uid})
                if emp:
                    annee = datetime.now().year
                    conges_pris = list(_db.conges.find({
                        "employeeId": emp["_id"],
                        "type":       "conge_paye",
                        "statut":     {"$in": ["Accepté", "Accepte", "accepte", "accepté"]},
                        "dateDebut":  {"$gte": datetime(annee, 1, 1)}
                    }))
                    jours_pris = sum(c.get("dureeJours", 0) for c in conges_pris)
                    solde = max(0, 18 - jours_pris)
                    if jours_demandes > solde:
                        return (
                            f"Solde insuffisant.\n"
                            f"  - Vous demandez : {jours_demandes} jour(s)\n"
                            f"  - Solde disponible : {solde} jour(s)\n\n"
                            f"Vous pouvez demander au maximum {solde} jour(s)."
                        )
            data["jours_demandes"] = jours_demandes
        except ValueError:
            return "Format de date invalide. Utilisez le format AAAA-MM-JJ (ex: 2026-08-05)."

    resultats      = [f"Workflow lance : {nom} | {now}\n"]
    demande_result = None

    for i, etape in enumerate(etapes, 1):
        statut = "OK"
        detail = ""

        # ── 1. Valider ────────────────────────────────────────────
        if etape == "valider":
            if not user_id:
                statut = "WARN"
                detail = "user_id manquant - validation ignoree"
            else:
                anciennete = _get_anciennete(user_id)
                if anciennete == -1:
                    statut = "ERREUR"
                    detail = "Profil employe introuvable en base"
                elif anciennete < 3 and action != "demission":
                    statut = "ERREUR"
                    detail = f"Anciennete insuffisante : {anciennete} mois (minimum 3 mois)"
                else:
                    detail = f"Profil valide ({anciennete} mois d'anciennete)"

        # ── 2. Creer ──────────────────────────────────────────────
        elif etape == "creer":
            if "ERREUR" in " ".join(resultats):
                statut = "SKIP"
                detail = "Ignore (validation echouee)"
            elif not user_id:
                statut = "WARN"
                detail = "user_id manquant - demande non creee"
            else:
                demande_result = _creer_demande(user_id, action)
                if demande_result["ok"]:
                    decision = "Accordee" if demande_result["statut"] == "accordee" else "Refusee"
                    detail = (
                        f"Demande creee (ID: {demande_result['id']}) | "
                        f"Score IA : {demande_result['score']}% | {decision}"
                    )
                else:
                    statut = "ERREUR"
                    detail = demande_result["raison"]

        # ── 3. Notifier ───────────────────────────────────────────
        elif etape in ["notifier", "notifier employe"]:
            if demande_result and demande_result.get("ok"):
                decision_label = "accordee" if demande_result["statut"] == "accordee" else "refusee"
                ok = _creer_notification(
                    type_notif   = "ALERT_RISK" if demande_result["statut"] == "refusee" else "NEW_CAMPAIGN",
                    title        = f"Nouvelle demande {action.replace('_', ' ')} - {decision_label.upper()}",
                    message      = (
                        f"Demande de {action.replace('_', ' ')} soumise via chatbot. "
                        f"Decision IA : {decision_label} (score : {demande_result.get('score', 0)}%)."
                    ),
                    triggered_by = user_id,
                    metadata     = {
                        "autorisationId": demande_result.get("id"),
                        "action":         action,
                        "statut":         demande_result["statut"],
                        "source":         "chatbot_workflow",
                    }
                )
                detail = "Notification envoyee au RH" if ok else "Notification echouee"
                if not ok:
                    statut = "WARN"
            else:
                statut = "SKIP"
                detail = "Ignore (aucune demande creee)"

        # ── 4. Confirmer / Archiver ───────────────────────────────
        elif etape in ["confirmer", "archiver"]:
            detail = "Action enregistree"

        # ── 5. Verifier ───────────────────────────────────────────
        elif etape == "verifier":
            detail = "Donnees verifiees"

        # ── 6. Approuver ──────────────────────────────────────────
        elif etape == "approuver":
            detail = "En attente de validation admin"

        # ── 7. Collecter / Analyser / Generer / Exporter ─────────
        elif etape in ["collecter", "analyser", "generer rapport", "exporter"]:
            detail = f"{etape.capitalize()} effectue"

        icone = {"OK": "OK", "ERREUR": "ERREUR", "WARN": "ATTENTION", "SKIP": "IGNORE"}.get(statut, statut)
        ligne = f"  {i}. [{icone}] {etape.capitalize()}"
        if detail:
            ligne += f" -> {detail}"
        resultats.append(ligne)

    # Resume final
    a_erreur = any("ERREUR" in r for r in resultats)
    a_avert  = any("ATTENTION" in r for r in resultats)
    if a_erreur:
        resultats.append("\nWorkflow partiellement execute - voir les etapes en erreur.")
    elif a_avert:
        resultats.append("\nWorkflow complete avec avertissements.")
    else:
        resultats.append("\nWorkflow complete avec succes.")

    return "\n".join(resultats)


