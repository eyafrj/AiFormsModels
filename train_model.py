import pickle
import json
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

# ── Charger le dataset ───────────────────────────────────────────────────────
df = pd.read_csv("dataset_final_complet.csv")

# ── Encodage ─────────────────────────────────────────────────────────────────
contrat_classes = ["CDI", "CDD", "Stage", "Freelance"]
action_classes  = ["demission", "reclamation_salaire", "conge_annuel", "teletravail", "formation"]

contrat_map = {c: i for i, c in enumerate(contrat_classes)}
action_map  = {a: i for i, a in enumerate(action_classes)}

df["type_contrat_enc"]    = df["type_contrat"].map(contrat_map).fillna(0).astype(int)
df["action_demandee_enc"] = df["action_demandee"].map(action_map).fillna(0).astype(int)
df["solde_conges"]        = df["solde_conges"].clip(0, 18)

# ── Correction logique métier RH sur le dataset ───────────────────────────────
def corriger_autorisation(row):
    action      = row["action_demandee"]
    anciennete  = row["anciennete_mois"]
    faute       = row["faute_disciplinaire"]
    absences    = row["nb_absences"]
    performance = row["performance"]
    solde       = row["solde_conges"]
    taux        = row["taux_objectifs"]

    # — Refus obligatoires —
    if faute == 1:
        return 0
    if anciennete == 0:
        return 0
    if anciennete < 3 and action not in ["demission", "reclamation_salaire"]:
        return 0
    if anciennete < 6 and action == "reclamation_salaire":
        return 0
    if absences > 5 and anciennete < 6:
        return 0
    if performance < 2 and anciennete < 6:
        return 0
    if action == "conge_annuel" and solde == 0:
        return 0
    if action == "teletravail" and (performance < 2 or taux < 50):
        return 0
    if action == "formation" and performance < 2:
        return 0

    # — Acceptations obligatoires —
    if action == "demission":
        return 1
    if action == "reclamation_salaire" and faute == 0:
        return 1

    # — Sinon garder la valeur originale —
    return row["autorisation"]

df["autorisation"] = df.apply(corriger_autorisation, axis=1)
print(f"Dataset corrigé : {df['autorisation'].value_counts().to_dict()}")

# ── Features & target ────────────────────────────────────────────────────────
FEATURES = [
    "anciennete_mois", "type_contrat_enc", "nb_absences", "nb_retards",
    "jours_absence", "solde_conges", "performance",
    "heures_sup", "taux_objectifs", "faute_disciplinaire",
    "nb_reclamations_actives", "niveau_poste", "action_demandee_enc"
]

X = df[FEATURES].fillna(0)
y = df["autorisation"]

# ── Entraînement ─────────────────────────────────────────────────────────────
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

model = RandomForestClassifier(n_estimators=200, max_depth=10, random_state=42)
model.fit(X_train, y_train)

# ── Évaluation ───────────────────────────────────────────────────────────────
y_pred = model.predict(X_test)
accuracy = round(accuracy_score(y_test, y_pred), 4)
print(f"Accuracy: {accuracy * 100:.2f}%")
print(classification_report(y_test, y_pred))

# ── Sauvegarder le modèle ────────────────────────────────────────────────────
with open("model.pkl", "wb") as f:
    pickle.dump(model, f)

# ── Sauvegarder la config ────────────────────────────────────────────────────
config = {
    "features": FEATURES,
    "contrat_classes": contrat_classes,
    "action_classes": action_classes,
    "accuracy": accuracy,
    "model_type": "RandomForestClassifier",
    "trained_samples": len(df),
    "description": "Modèle entraîné avec règles métier RH corrigées"
}

with open("model_config.json", "w") as f:
    json.dump(config, f, indent=2)

print("model.pkl et model_config.json sauvegardes")
