"""
ml/pipeline.py
--------------
Orchestrateur ML complet — Étape 2 du projet Smart eCommerce.
Lance dans l'ordre : preprocessing → scoring → classification → clustering → association
"""

import os
import json
from datetime import datetime


def run_ml_pipeline():
    """Lance le pipeline ML complet."""
    print("\n" + "=" * 60)
    print("  Smart eCommerce — Pipeline ML Complet")
    print(f"  Démarré le : {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    print("=" * 60)

    # ── Étape 1 : Preprocessing ──────────────────────────────────
    print("\n>>> ÉTAPE 1 : Preprocessing & Feature Engineering")
    from ml.preprocessing import prepare_ml_dataset as preprocess_pipeline
    df = preprocess_pipeline()

    # ── Étape 2 : Scoring + Top-K ────────────────────────────────
    print("\n>>> ÉTAPE 2 : Scoring Synthétique & Sélection Top-K")
    from ml.scoring import scoring_pipeline
    df, top_k, top_by_cat = scoring_pipeline(df, k=100)

    # ── Étape 3 : Classification ─────────────────────────────────
    print("\n>>> ÉTAPE 3 : Classification Supervisée (RF + XGBoost)")
    from ml.classification import classification_pipeline
    classif_results = classification_pipeline(df)

    # ── Étape 4 : Clustering ─────────────────────────────────────
    print("\n>>> ÉTAPE 4 : Clustering (KMeans + DBSCAN)")
    from ml.clustering import clustering_pipeline
    cluster_results, df = clustering_pipeline(df)

    # ── Étape 5 : Règles d'association ───────────────────────────
    print("\n>>> ÉTAPE 5 : Règles d'Association (Apriori)")
    from ml.association import association_pipeline
    assoc_results = association_pipeline(df)

    # ── Rapport Final ─────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  RAPPORT FINAL — PIPELINE ML")
    print("=" * 60)
    print(f"\n  Dataset")
    print(f"    Total produits     : {len(df)}")
    print(f"    Features créées    : 10")

    print(f"\n  Scoring Top-K")
    print(f"    Top-100 sélectionnés")
    print(f"    Score moyen Top-K  : {top_k['score'].mean():.4f}")

    print(f"\n  Classification")
    rf  = classif_results.get("random_forest", {})
    xgb = classif_results.get("xgboost", {})
    print(f"    Random Forest  — Accuracy: {rf.get('accuracy')} | F1: {rf.get('f1_score')}")
    print(f"    XGBoost        — Accuracy: {xgb.get('accuracy')} | F1: {xgb.get('f1_score')}")

    print(f"\n  Clustering")
    km = cluster_results.get("kmeans", {})
    db = cluster_results.get("dbscan", {})
    print(f"    KMeans  — {km.get('n_clusters')} clusters | Silhouette: {km.get('silhouette_score')}")
    print(f"    DBSCAN  — {db.get('n_clusters')} clusters | Silhouette: {db.get('silhouette_score')}")

    print(f"\n  Association")
    print(f"    Règles générées : {assoc_results.get('regles_boutiques', 0)}")

    print(f"\n  Fichiers générés dans data/ :")
    files = [
        "products_ml.csv",
        "products_scored.csv",
        "products_clustered.csv",
        "top_k_products.csv",
        "top_k_by_category.csv",
        "classification_results.json",
        "clustering_results.json",
        "association_results.json",
        "plots/clustering_pca.png",
    ]
    for f in files:
        path = f"data/{f}"
        exists = "✅" if os.path.exists(path) else "❌"
        print(f"    {exists} {path}")

    print("\n" + "=" * 60)
    print("  Pipeline ML terminé avec succès !")
    print("=" * 60)


if __name__ == "__main__":
    run_ml_pipeline()
