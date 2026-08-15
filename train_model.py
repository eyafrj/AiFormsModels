import pickle
import json
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

# ── Charger le dataset ───────────────────────────────────────────────────────
df = pd.read_csv("dataset_final_complet.csv")

# ── Encodage de base ─────────────────────────────────────────────────────────
contrat_classes = ["CDI", "CDD", "Stage", "Freelance"]
action_classes  = ["demission", "reclamation_salaire", "conge_annuel", "teletravail", "formation"]

contrat_map = {c: i for i, c in enumerate(contrat_classes)}
action_map  = {a: i for i, a in enumerate(action_classes)}

df["type_contrat_enc"]    = df["type_contrat"].map(contrat_map).fillna(0).astype(int)
df["action_demandee_enc"] = df["action_demandee"].map(action_map).fillna(0).astype(int)
df["solde_conges"]        = df["solde_conges"].clip(0, 18)

# ── Correction des cas metier incorrects dans le dataset ─────────────────────
# Faute disciplinaire = refus SAUF pour demission (droit fondamental)
df.loc[
    (df["faute_disciplinaire"] == 1) & (df["action_demandee"] != "demission"),
    "autorisation"
] = 0
# Anciennete 0 = toujours refus (sauf demission)
df.loc[
    (df["anciennete_mois"] == 0) & (df["action_demandee"] != "demission"),
    "autorisation"
] = 0
# Solde conges = 0 pour conge_annuel = toujours refus
df.loc[(df["action_demandee"] == "conge_annuel") & (df["solde_conges"] == 0), "autorisation"] = 0
# Demission = toujours accordee
df.loc[df["action_demandee"] == "demission", "autorisation"] = 1

print("Dataset apres corrections :")
print(df["autorisation"].value_counts().to_dict())
print("Faute=1 et accordee (demission uniquement) :",
      len(df[(df["faute_disciplinaire"]==1) & (df["autorisation"]==1)]))

# ══════════════════════════════════════════════════════════════════════════════
# NOUVELLES FEATURES DERIVEES DES REGLES METIER
# Le modele apprend lui-meme le poids de chaque regle
# → le score final reflete directement le niveau de confiance
# ══════════════════════════════════════════════════════════════════════════════

# 1. Eligibilite anciennete (regle : minimum 3 mois sauf demission)
df["eligible_anciennete"] = (
    (df["anciennete_mois"] >= 3) |
    (df["action_demandee"] == "demission")
).astype(int)

# 2. Anciennete suffisante pour reclamation salaire (regle : 6 mois)
df["eligible_reclamation"] = (
    (df["action_demandee"] != "reclamation_salaire") |
    (df["anciennete_mois"] >= 6)
).astype(int)

# 3. Solde conges suffisant pour conge annuel (regle : solde > 0)
df["eligible_conge"] = (
    (df["action_demandee"] != "conge_annuel") |
    (df["solde_conges"] > 0)
).astype(int)

# 4. Profil teletravail (regle : performance >= 2 ET taux_objectifs >= 50)
df["eligible_teletravail"] = (
    (df["action_demandee"] != "teletravail") |
    ((df["performance"] >= 2) & (df["taux_objectifs"] >= 50))
).astype(int)

# 5. Profil formation (regle : performance >= 2)
df["eligible_formation"] = (
    (df["action_demandee"] != "formation") |
    (df["performance"] >= 2)
).astype(int)

# 6. Absence de faute disciplinaire (bloque tout SAUF demission)
df["sans_faute"] = (
    (df["faute_disciplinaire"] == 0) |
    (df["action_demandee"] == "demission")
).astype(int)

# 7. Score de profil global (combine performance + taux_objectifs)
# Normalise entre 0 et 1
df["score_profil"] = (
    (df["performance"] / 5.0) * 0.5 +
    (df["taux_objectifs"].clip(0, 100) / 100.0) * 0.5
).round(3)

# 8. Score anciennete normalise (plus l'anciennete est haute, plus c'est bon)
# Plafonne a 120 mois (10 ans)
df["score_anciennete"] = (df["anciennete_mois"].clip(0, 120) / 120.0).round(3)

# 9. Score absences (inverse : moins d'absences = meilleur score)
# nb_absences max observe = ~10
df["score_absences"] = (1 - (df["nb_absences"].clip(0, 10) / 10.0)).round(3)

# 10. Eligibilite globale (toutes les regles respectees)
df["eligible_global"] = (
    df["eligible_anciennete"] &
    df["eligible_reclamation"] &
    df["eligible_conge"] &
    df["eligible_teletravail"] &
    df["eligible_formation"] &
    df["sans_faute"]  # sans_faute inclut deja l'exception demission
).astype(int)

# ── Verification distribution ─────────────────────────────────────────────────
print("Distribution autorisation :", df["autorisation"].value_counts().to_dict())
print("eligible_global :", df["eligible_global"].value_counts().to_dict())
print("Correlation eligible_global / autorisation :",
      round(df["eligible_global"].corr(df["autorisation"]), 3))

# ── Features & target ────────────────────────────────────────────────────────
FEATURES = [
    # Features originales
    "anciennete_mois",
    "type_contrat_enc",
    "nb_absences",
    "nb_retards",
    "jours_absence",
    "solde_conges",
    "performance",
    "heures_sup",
    "taux_objectifs",
    "faute_disciplinaire",
    "nb_reclamations_actives",
    "niveau_poste",
    "action_demandee_enc",
    # Nouvelles features derivees des regles metier
    "eligible_anciennete",
    "eligible_reclamation",
    "eligible_conge",
    "eligible_teletravail",
    "eligible_formation",
    "sans_faute",
    "score_profil",
    "score_anciennete",
    "score_absences",
    "eligible_global",
]

X = df[FEATURES].fillna(0)
y = df["autorisation"]

# ── Entrainement ─────────────────────────────────────────────────────────────
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

model = RandomForestClassifier(
    n_estimators=300,
    max_depth=12,
    min_samples_leaf=2,
    random_state=42,
    class_weight="balanced"
)
model.fit(X_train, y_train)

# ── Evaluation ───────────────────────────────────────────────────────────────
y_pred   = model.predict(X_test)
accuracy = round(accuracy_score(y_test, y_pred), 4)
print(f"\nAccuracy : {accuracy * 100:.2f}%")
print(classification_report(y_test, y_pred))

# Importance des features
importances = pd.Series(model.feature_importances_, index=FEATURES)
print("\nTop 10 features les plus importantes :")
print(importances.sort_values(ascending=False).head(10).to_string())

# ── Sauvegarder ──────────────────────────────────────────────────────────────
with open("model.pkl", "wb") as f:
    pickle.dump(model, f)

config = {
    "features":        FEATURES,
    "contrat_classes": contrat_classes,
    "action_classes":  action_classes,
    "accuracy":        accuracy,
    "model_type":      "RandomForestClassifier",
    "trained_samples": len(df),
    "description":     "Modele enrichi - regles metier integrees comme features"
}

with open("model_config.json", "w") as f:
    json.dump(config, f, indent=2)

print("\nmodel.pkl et model_config.json sauvegardes")
