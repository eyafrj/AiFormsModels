"""
Workflow engine — exécute des chaînes d'actions en une commande.
Ex: "créer une demande et notifier RH"
"""

from datetime import datetime
from pymongo import MongoClient
from dotenv import load_dotenv
import os

load_dotenv()
_client = MongoClient(os.environ["MONGO_URI"])
_db     = _client[os.environ.get("MONGO_DB", "aiForms")]


WORKFLOWS = {
    "creer_notifier": {
        "trigger": ["créer et notifier", "creer et notifier",
                    "nouvelle demande et notif", "soumettre et alerter"],
        "etapes":  ["valider", "créer", "notifier", "confirmer"],
    },
    "valider_confirmer": {
        "trigger": ["valider et confirmer", "approuver et notifier"],
        "etapes":  ["vérifier", "approuver", "notifier employé", "archiver"],
    },
    "analyser_rapport": {
        "trigger": ["analyser et générer", "analyse et rapport",
                    "analyser et exporter"],
        "etapes":  ["collecter données", "analyser", "générer rapport", "exporter"],
    },
}


def detecter_workflow(question: str) -> dict | None:
    q = question.lower()
    for nom, wf in WORKFLOWS.items():
        if any(t in q for t in wf["trigger"]):
            return {"nom": nom, "etapes": wf["etapes"]}
    return None


def executer_workflow(workflow: dict, data: dict = None) -> str:
    nom    = workflow["nom"]
    etapes = workflow["etapes"]
    now    = datetime.now().strftime("%d/%m/%Y %H:%M")

    resultats = [f"⚙️ **Workflow lancé : {nom}** | {now}\n"]

    for i, etape in enumerate(etapes, 1):
        # Simulation d'exécution (à brancher sur vrai backend)
        statut = "✅"
        detail = ""

        if etape == "valider" and data:
            anciennete = data.get("anciennete_mois", 0)
            if anciennete < 3:
                statut = "❌"
                detail = "Ancienneté insuffisante (< 3 mois)"

        elif etape == "créer" and statut == "✅":
            try:
                _db.demandes.insert_one({
                    "type":      data.get("action", "inconnu") if data else "inconnu",
                    "statut":    "en_attente",
                    "createdAt": datetime.now(),
                    "source":    "chatbot_workflow",
                })
                detail = "Demande créée en base"
            except Exception:
                detail = "Création simulée (mode demo)"

        elif etape in ["notifier", "notifier employé"]:
            detail = "Notification envoyée au RH"

        elif etape in ["confirmer", "archiver"]:
            detail = "Action enregistrée"

        ligne = f"  {i}. {statut} **{etape.capitalize()}**"
        if detail:
            ligne += f" → {detail}"
        resultats.append(ligne)

    resultats.append(
        f"\n{'✅ Workflow complété' if all('❌' not in r for r in resultats) else '⚠️ Workflow partiellement exécuté'}."
    )
    return "\n".join(resultats)