# -*- coding: utf-8 -*-
import pickle
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, confusion_matrix

DIMS     = ['engagement', 'satisfaction', 'stress', 'fit_organisation', 'risque_depart']
MIN_REAL = 5


def incoh_stress(vec, seuil):
    """Exces d'incoherence engagement vs stress (burn-out)."""
    vec = np.atleast_2d(vec)
    return np.maximum(np.abs(vec[:, 0] - (100 - vec[:, 2])) - seuil, 0)


def incoh_sat_risque(vec, seuil):
    """Exces d'incoherence satisfaction vs risque_depart (contradiction)."""
    vec = np.atleast_2d(vec)
    return np.maximum(np.abs(vec[:, 1] - (100 - vec[:, 4])) - seuil, 0)


def augmenter(data, s_stress, s_sat):
    i1 = incoh_stress(data, s_stress).reshape(-1, 1)
    i2 = incoh_sat_risque(data, s_sat).reshape(-1, 1)
    return np.column_stack([data, i1, i2])


# ── 1. CHARGER DONNEES CSV ────────────────────────────────────────────────────
def charger_donnees_csv(path='dataset_rh_ANOMALIE.csv'):
    try:
        import pandas as pd
        df     = pd.read_csv(path)
        data   = df[DIMS].values.astype(np.float32)
        labels = df['anomalie_connue'].values if 'anomalie_connue' in df.columns else None
        print("[CSV] %d profils charges (%d anomalies)" % (
            len(data), np.sum(labels == 'oui') if labels is not None else 0
        ))
        return data, labels
    except Exception as e:
        print("[CSV] Erreur : %s" % e)
        return None, None


# ── 2. DONNEES SYNTHETIQUES (fallback) ────────────────────────────────────────
def generer_profils_synthetiques(n=2000):
    np.random.seed(42)
    data = []
    for _ in range(n):
        base         = np.random.uniform(35, 90)
        engagement   = np.clip(base + np.random.normal(0, 8),  15, 98)
        satisfaction = np.clip(base + np.random.normal(0, 10), 15, 98)
        stress       = np.clip(100 - base + np.random.normal(0, 10), 5, 85)
        fit          = np.clip(base + np.random.normal(0, 8),  15, 98)
        risque       = np.clip(100 - base + np.random.normal(0, 8),  5, 80)
        data.append([engagement, satisfaction, stress, fit, risque])
    return np.array(data, dtype=np.float32)


# ── 3. ISOLATION FOREST ───────────────────────────────────────────────────────
def entrainer_isolation_forest(data, contamination=0.05):
    scaler      = StandardScaler()
    data_scaled = scaler.fit_transform(data)
    iso         = IsolationForest(n_estimators=200, contamination=contamination, random_state=42)
    iso.fit(data_scaled)
    scores = iso.decision_function(data_scaled)
    print("\n-- Isolation Forest --")
    print("  Contamination utilisee : %.3f" % contamination)
    print("  Score moyen : %.4f" % np.mean(scores))
    print("  Score min   : %.4f" % np.min(scores))
    print("  Anomalies detectees sur train : %d/%d" % (np.sum(iso.predict(data_scaled) == -1), len(data)))
    return iso, scaler


# ── 4. EVALUATION ─────────────────────────────────────────────────────────────
def evaluer_sur_labels(iso_model, iso_scaler, data, labels):
    if labels is None:
        return None, None
    y_true      = (labels == 'oui').astype(int)
    data_scaled = iso_scaler.transform(data)
    y_pred      = (iso_model.predict(data_scaled) == -1).astype(int)
    print("\n-- Evaluation vs anomalies connues --")
    print("Matrice de confusion :")
    print(confusion_matrix(y_true, y_pred))
    print(classification_report(y_true, y_pred, target_names=['normal', 'anomalie'], zero_division=0))
    return y_true, y_pred


def diagnostiquer_faux_negatifs(data, y_true, y_pred):
    if y_true is None:
        return
    DIMS_AUG = DIMS + ['incoh_stress', 'incoh_sat_risque']
    fn_mask  = (y_true == 1) & (y_pred == 0)
    tp_mask  = (y_true == 1) & (y_pred == 1)
    print("\n-- Diagnostic faux negatifs --")
    print("  Anomalies ratees    : %d" % fn_mask.sum())
    print("  Anomalies detectees : %d" % tp_mask.sum())
    if fn_mask.sum() > 0:
        print("  Profil moyen - RATEES :")
        for nom, val in zip(DIMS_AUG, data[fn_mask].mean(axis=0)):
            print("    %-22s : %.2f" % (nom, val))
    if tp_mask.sum() > 0:
        print("  Profil moyen - DETECTEES :")
        for nom, val in zip(DIMS_AUG, data[tp_mask].mean(axis=0)):
            print("    %-22s : %.2f" % (nom, val))


def percentile_score(iso_model, iso_scaler, data_train, vec_test):
    scores_train = iso_model.decision_function(iso_scaler.transform(data_train))
    score_test   = iso_model.decision_function(iso_scaler.transform(vec_test))[0]
    rang         = (scores_train < score_test).mean() * 100
    return score_test, rang


# ── 5. MAIN ───────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    data_reelle, labels = charger_donnees_csv()

    if data_reelle is not None and len(data_reelle) >= MIN_REAL:
        print("[OK] Donnees CSV (%d profils)" % len(data_reelle))
        data = data_reelle
    else:
        print("[WARN] Donnees insuffisantes -> fallback synthetique")
        data   = generer_profils_synthetiques(2000)
        labels = None

    # Seuils calcules sur les donnees reelles
    s_stress = float(np.median(np.abs(data[:, 0] - (100 - data[:, 2]))))
    s_sat    = float(np.median(np.abs(data[:, 1] - (100 - data[:, 4]))))
    print("\n  Seuil incoh stress/engagement  : %.2f" % s_stress)
    print("  Seuil incoh satisfaction/risque : %.2f" % s_sat)

    data_aug = augmenter(data, s_stress, s_sat)

    contamination = max(0.01, min(0.5, np.mean(labels == 'oui'))) if labels is not None else 0.05

    iso_model, iso_scaler = entrainer_isolation_forest(data_aug, contamination=contamination)

    y_true, y_pred = evaluer_sur_labels(iso_model, iso_scaler, data_aug, labels)
    diagnostiquer_faux_negatifs(data_aug, y_true, y_pred)

    with open('isolation_forest.pkl', 'wb') as f:
        pickle.dump({'model': iso_model, 'scaler': iso_scaler, 's_stress': s_stress, 's_sat': s_sat}, f)
    print("\n[OK] Isolation Forest sauvegarde")

    # ── Tests ─────────────────────────────────────────────────────
    print("\n-- Tests de validation --")

    def tester(nom, scores):
        vec_base = np.array([[scores[d] for d in DIMS]], dtype=np.float32)
        vec      = augmenter(vec_base, s_stress, s_sat)
        score, rang = percentile_score(iso_model, iso_scaler, data_aug, vec)
        pred     = iso_model.predict(iso_scaler.transform(vec))[0]
        resultat = "ANOMALIE" if pred == -1 else "Normal"
        frontiere = " (FRONTIERE)" if abs(score) < 0.03 else ""
        print("\n%s" % nom)
        print("  IsoF : score=%.4f (percentile=%.0f%%) -> %s%s" % (score, rang, resultat, frontiere))

    tester("Profil normal", {
        'engagement': 75, 'satisfaction': 70, 'stress': 25, 'fit_organisation': 68, 'risque_depart': 20
    })
    tester("Burn-out (stress=96, engagement=88, satisfaction=85)", {
        'engagement': 88, 'satisfaction': 85, 'stress': 96, 'fit_organisation': 80, 'risque_depart': 15
    })
    tester("Contradiction (satisfaction=88, risque=85)", {
        'engagement': 80, 'satisfaction': 88, 'stress': 25, 'fit_organisation': 75, 'risque_depart': 85
    })
    tester("Desengagement total", {
        'engagement': 10, 'satisfaction': 15, 'stress': 80, 'fit_organisation': 20, 'risque_depart': 90
    })
    tester("Tout moyen (cas ambigu)", {
        'engagement': 52, 'satisfaction': 55, 'stress': 58, 'fit_organisation': 50, 'risque_depart': 54
    })
    tester("Profil Eya (stress=90.5, eng=78.8, sat=67.7)", {
        'engagement': 78.8, 'satisfaction': 67.7, 'stress': 90.5, 'fit_organisation': 50, 'risque_depart': 50
    })
