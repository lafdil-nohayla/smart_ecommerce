"""
ml/classification.py
---------------------
Classification supervisée des produits.
Modèles : Random Forest + XGBoost
Cible : prédire si un produit est "Top" (score >= seuil)
"""

import pandas as pd
import numpy as np
import os
import json
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    classification_report, accuracy_score,
    f1_score, precision_score, recall_score
)
import xgboost as xgb


def prepare_classification_data(df: pd.DataFrame, score_threshold: float = None) -> tuple:
    df = df.copy()
    if score_threshold is None:
        score_threshold = df["score"].quantile(0.75)

    df["is_top"] = (df["score"] >= score_threshold).astype(int)
    print(f"[Classification] Seuil : {score_threshold:.4f}")
    print(f"  Produits Top     : {df['is_top'].sum()} ({df['is_top'].mean()*100:.1f}%)")
    print(f"  Produits Non-Top : {(df['is_top']==0).sum()}")

    feature_cols = [
        "prix_norm", "rating_norm", "popularite_norm",
        "remise_norm", "has_promo", "disponible",
        "desc_length_norm", "stock_norm",
        "plateforme_enc", "categorie_enc"
    ]
    available = [c for c in feature_cols if c in df.columns]
    X = df[available].fillna(0).values
    y = df["is_top"].values
    return X, y, available, score_threshold


def train_random_forest(X_train, y_train, X_test, y_test, feature_names) -> tuple:
    print("\n[Classification] Random Forest...")
    rf = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42, n_jobs=-1)
    rf.fit(X_train, y_train)
    y_pred = rf.predict(X_test)

    metrics = {
        "model":     "Random Forest",
        "accuracy":  round(accuracy_score(y_test, y_pred), 4),
        "f1_score":  round(f1_score(y_test, y_pred, average="weighted"), 4),
        "precision": round(precision_score(y_test, y_pred, average="weighted"), 4),
        "recall":    round(recall_score(y_test, y_pred, average="weighted"), 4),
    }
    print(f"  Accuracy  : {metrics['accuracy']}")
    print(f"  F1 Score  : {metrics['f1_score']}")
    print(f"  Precision : {metrics['precision']}")
    print(f"  Recall    : {metrics['recall']}")

    importances = dict(zip(feature_names, rf.feature_importances_.round(4)))
    importances = dict(sorted(importances.items(), key=lambda x: x[1], reverse=True))
    print(f"  Top features : {list(importances.items())[:5]}")
    metrics["feature_importance"] = importances

    print("\n  Rapport de classification :")
    print(classification_report(y_test, y_pred, target_names=["Non-Top", "Top"]))
    return metrics, rf


def train_xgboost(X_train, y_train, X_test, y_test, feature_names) -> tuple:
    print("\n[Classification] XGBoost...")
    xgb_model = xgb.XGBClassifier(
        n_estimators=100, max_depth=6, learning_rate=0.1,
        random_state=42, eval_metric="logloss", verbosity=0
    )
    xgb_model.fit(X_train, y_train)
    y_pred = xgb_model.predict(X_test)

    metrics = {
        "model":     "XGBoost",
        "accuracy":  round(accuracy_score(y_test, y_pred), 4),
        "f1_score":  round(f1_score(y_test, y_pred, average="weighted"), 4),
        "precision": round(precision_score(y_test, y_pred, average="weighted"), 4),
        "recall":    round(recall_score(y_test, y_pred, average="weighted"), 4),
    }
    print(f"  Accuracy  : {metrics['accuracy']}")
    print(f"  F1 Score  : {metrics['f1_score']}")
    print(f"  Precision : {metrics['precision']}")
    print(f"  Recall    : {metrics['recall']}")

    importances = dict(zip(feature_names, xgb_model.feature_importances_.round(4)))
    importances = dict(sorted(importances.items(), key=lambda x: x[1], reverse=True))
    print(f"  Top features : {list(importances.items())[:5]}")
    metrics["feature_importance"] = importances

    print("\n  Rapport de classification :")
    print(classification_report(y_test, y_pred, target_names=["Non-Top", "Top"]))
    return metrics, xgb_model


def classification_pipeline(df: pd.DataFrame) -> dict:
    print("\n" + "="*60)
    print("  CLASSIFICATION SUPERVISÉE")
    print("="*60)

    X, y, feature_names, threshold = prepare_classification_data(df)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    print(f"\n  Train : {len(X_train)} | Test : {len(X_test)}")

    rf_metrics, _  = train_random_forest(X_train, y_train, X_test, y_test, feature_names)
    xgb_metrics, _ = train_xgboost(X_train, y_train, X_test, y_test, feature_names)

    print("\n" + "="*60)
    print("  COMPARAISON DES MODÈLES")
    print("="*60)
    print(f"  {'Modèle':<20} {'Accuracy':>10} {'F1':>10} {'Precision':>10} {'Recall':>10}")
    print(f"  {'-'*60}")
    for m in [rf_metrics, xgb_metrics]:
        print(f"  {m['model']:<20} {m['accuracy']:>10} {m['f1_score']:>10} {m['precision']:>10} {m['recall']:>10}")

    results = {
        "threshold":     threshold,
        "train_size":    len(X_train),
        "test_size":     len(X_test),
        "random_forest": rf_metrics,
        "xgboost":       xgb_metrics
    }
    os.makedirs("data", exist_ok=True)
    with open("data/classification_results.json", "w") as f:
        import numpy as np
        json.dump(results, f, indent=2, default=lambda x: float(x) if hasattr(x, "item") else str(x))
    print("\n  Résultats sauvegardés : data/classification_results.json")
    return results


if __name__ == "__main__":
    from ml.preprocessing import preprocess_pipeline
    from ml.scoring import scoring_pipeline
    df = preprocess_pipeline()
    df, _, _ = scoring_pipeline(df)
    classification_pipeline(df)
