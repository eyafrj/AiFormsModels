"""
Entraînement des modèles de scoring RH
Dataset : IBM HR Analytics Employee Attrition (réel)

Stratégie :
- engagement, satisfaction, stress → colonnes IBM directes (pas de prédiction)
- fit_organisation → GradientBoosting (YearsAtCompany prédit depuis profil)
- risque_depart    → GradientBoostingClassifier (Attrition prédit depuis tout)
"""
import pickle
import json
import pandas as pd
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor, GradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score, accuracy_score
from sklearn.preprocessing import LabelEncoder

# ── Charger le dataset IBM ────────────────────────────────────────
df = pd.read_csv('WA_Fn-UseC_-HR-Employee-Attrition.csv')
print(f"Dataset IBM chargé : {len(df)} employés")

# ── Encodage colonnes catégorielles ──────────────────────────────
encoders = {}
cat_cols = ['BusinessTravel', 'Department', 'EducationField',
            'Gender', 'JobRole', 'MaritalStatus', 'OverTime']

for col in cat_cols:
    le = LabelEncoder()
    df[col + '_enc'] = le.fit_transform(df[col])
    encoders[col] = list(le.classes_)

# ── Normalisation des scores directs IBM (0-100) ──────────────────
# Ces colonnes sont des réponses directes au questionnaire IBM
# → pas besoin de les prédire, on les normalise directement

print("\n── Scores directs IBM (normalisés 0-100) ─────────────────")
print(f"  engagement    ← JobInvolvement  (1-4) → 0-100")
print(f"  satisfaction  ← JobSatisfaction (1-4) → 0-100")
print(f"  stress        ← WorkLifeBalance inversé (1-4) → 0-100")

# ── Modèle fit_organisation ───────────────────────────────────────
# Prédit la stabilité/fit depuis le profil démographique
FEATURES_FIT = [
    'Age', 'NumCompaniesWorked', 'TotalWorkingYears',
    'YearsInCurrentRole', 'YearsSinceLastPromotion',
    'YearsWithCurrManager', 'JobLevel', 'StockOptionLevel',
    'Education', 'EducationField_enc', 'Department_enc',
    'JobRole_enc', 'MonthlyIncome', 'PercentSalaryHike'
]

df['target_fit'] = (df['YearsAtCompany'] / df['YearsAtCompany'].max()) * 100

X_fit = df[FEATURES_FIT].fillna(0)
y_fit = df['target_fit']
X_train, X_test, y_train, y_test = train_test_split(X_fit, y_fit, test_size=0.2, random_state=42)

model_fit = GradientBoostingRegressor(
    n_estimators=200, max_depth=4, learning_rate=0.05,
    subsample=0.8, random_state=42
)
model_fit.fit(X_train, y_train)
mae_fit = round(mean_absolute_error(y_test, model_fit.predict(X_test)), 2)
r2_fit  = round(r2_score(y_test, model_fit.predict(X_test)), 4)
print(f"\n── Modèles ML ────────────────────────────────────────────")
print(f"  fit_organisation     → MAE: {mae_fit:5.2f} | R²: {r2_fit:.4f}")

# ── Modèle risque_depart ──────────────────────────────────────────
# Prédit la probabilité de départ (Attrition) depuis tout le profil
FEATURES_RISQUE = [
    'Age', 'OverTime_enc', 'DistanceFromHome', 'BusinessTravel_enc',
    'JobLevel', 'MonthlyIncome', 'NumCompaniesWorked',
    'YearsAtCompany', 'YearsSinceLastPromotion', 'YearsWithCurrManager',
    'StockOptionLevel', 'TrainingTimesLastYear', 'MaritalStatus_enc',
    'EnvironmentSatisfaction', 'JobInvolvement', 'JobSatisfaction',
    'RelationshipSatisfaction', 'WorkLifeBalance'
]

df['target_risque'] = (df['Attrition'] == 'Yes').astype(int)

X_risque = df[FEATURES_RISQUE].fillna(0)
y_risque = df['target_risque']
X_train, X_test, y_train, y_test = train_test_split(X_risque, y_risque, test_size=0.2, random_state=42)

model_risque = GradientBoostingClassifier(
    n_estimators=200, max_depth=4, learning_rate=0.05,
    subsample=0.8, random_state=42
)
model_risque.fit(X_train, y_train)
acc_risque = round(accuracy_score(y_test, model_risque.predict(X_test)), 4)
print(f"  risque_depart        → Accuracy: {acc_risque:.4f}")

# ── Sauvegarder ───────────────────────────────────────────────────
modeles = {
    'fit_organisation': model_fit,
    'risque_depart':    model_risque
}

with open('scoring_models.pkl', 'wb') as f:
    pickle.dump(modeles, f)

config = {
    'features_fit':    FEATURES_FIT,
    'features_risque': FEATURES_RISQUE,
    'encoders':        encoders,
    'metriques': {
        'engagement':       {'methode': 'direct IBM JobInvolvement (1-4) → 0-100'},
        'satisfaction':     {'methode': 'direct IBM JobSatisfaction (1-4) → 0-100'},
        'stress':           {'methode': 'direct IBM WorkLifeBalance inversé (1-4) → 0-100'},
        'fit_organisation': {'mae': mae_fit, 'r2': r2_fit, 'methode': 'GradientBoosting'},
        'risque_depart':    {'accuracy': acc_risque, 'methode': 'GradientBoostingClassifier'}
    },
    'model_type':      'IBM HR Analytics — Direct + GradientBoosting',
    'trained_samples': len(df),
    'source':          'IBM HR Analytics Employee Attrition Dataset'
}

with open('scoring_config.json', 'w') as f:
    json.dump(config, f, indent=2, ensure_ascii=False)

print("\n✅ scoring_models.pkl et scoring_config.json sauvegardés")
