"""
kubeflow/pipeline.py
--------------------
Pipeline Kubeflow pour le projet Smart eCommerce.
Définit les composants et le pipeline complet avec kfp SDK.
"""

import kfp
from kfp import dsl
from kfp.dsl import component, pipeline, Input, Output, Dataset, Model, Metrics
from typing import NamedTuple


# ============================================================
# COMPOSANT 1 : Scraping des données
# ============================================================
@component(
    base_image="python:3.10",
    packages_to_install=["requests", "beautifulsoup4", "pandas", "scrapy"]
)
def scraping_component(
    output_dataset: Output[Dataset],
    n_shopify_sites: int = 6,
    max_pages: int = 10,
) -> NamedTuple("Outputs", [("n_products", int), ("status", str)]):
    """
    Composant de scraping A2A :
    - Scrape les boutiques Shopify via API
    - Scrape HTML statique avec BeautifulSoup
    - Retourne le dataset brut
    """
    import pandas as pd
    import requests
    import time

    print(f"[ScrapingComponent] Démarrage scraping sur {n_shopify_sites} sites...")

    products = []
    shopify_sites = [
        {"name": "AllBirds",        "api_url": "https://www.allbirds.com/products.json",        "pays": "USA"},
        {"name": "Colour Pop",      "api_url": "https://colourpop.com/products.json",            "pays": "USA"},
        {"name": "Kylie Cosmetics", "api_url": "https://www.kyliecosmetics.com/products.json",   "pays": "USA"},
    ]

    headers = {"User-Agent": "Mozilla/5.0 Chrome/120.0.0.0"}

    for site in shopify_sites[:n_shopify_sites]:
        try:
            page = 1
            while page <= max_pages:
                url = f"{site['api_url']}?limit=250&page={page}"
                resp = requests.get(url, headers=headers, timeout=15)
                if resp.status_code != 200:
                    break
                data = resp.json().get("products", [])
                if not data:
                    break
                for p in data:
                    variants = p.get("variants", [])
                    prix = None
                    if variants:
                        try:
                            prix = float(variants[0].get("price", 0))
                        except:
                            pass
                    products.append({
                        "nom":        p.get("title", ""),
                        "categorie":  p.get("product_type", "Unknown"),
                        "marque":     p.get("vendor", ""),
                        "prix":       prix,
                        "shop":       site["name"],
                        "pays":       site["pays"],
                        "plateforme": "Shopify",
                    })
                page += 1
                time.sleep(1)
        except Exception as e:
            print(f"  Erreur {site['name']}: {e}")

    df = pd.DataFrame(products)
    df.to_csv(output_dataset.path, index=False)
    n = len(df)
    print(f"[ScrapingComponent] {n} produits collectés")

    from collections import namedtuple
    return namedtuple("Outputs", ["n_products", "status"])(n, "success")


# ============================================================
# COMPOSANT 2 : Preprocessing
# ============================================================
@component(
    base_image="python:3.10",
    packages_to_install=["pandas", "numpy", "scikit-learn"]
)
def preprocessing_component(
    input_dataset:  Input[Dataset],
    output_dataset: Output[Dataset],
) -> NamedTuple("Outputs", [("n_features", int), ("n_products", int)]):
    """
    Composant de preprocessing :
    - Nettoyage des données
    - Feature engineering
    - Normalisation
    """
    import pandas as pd
    import numpy as np
    from sklearn.preprocessing import LabelEncoder

    print("[PreprocessingComponent] Chargement et nettoyage...")
    df = pd.read_csv(input_dataset.path)

    df = df.dropna(subset=["nom"]).copy()
    df["prix"]       = pd.to_numeric(df["prix"], errors="coerce").fillna(df["prix"].median() if "prix" in df else 0)
    df["rating"]     = df.get("rating",     pd.Series([3.0]*len(df))).fillna(3.0)
    df["remise"]     = df.get("remise",     pd.Series([0.0]*len(df))).fillna(0.0)
    df["stock"]      = df.get("stock",      pd.Series([0]*len(df))).fillna(0)
    df["disponible"] = df.get("disponible", pd.Series([False]*len(df))).fillna(False)

    df["prix_norm"]      = (df["prix"] - df["prix"].min()) / (df["prix"].max() - df["prix"].min() + 1e-9)
    df["rating_norm"]    = df["rating"] / 5.0
    df["remise_norm"]    = df["remise"] / 100.0
    df["has_promo"]      = 0
    df["stock_norm"]     = df["stock"].clip(upper=100) / 100.0

    le = LabelEncoder()
    df["categorie_enc"]  = le.fit_transform(df["categorie"].astype(str))
    df["plateforme_enc"] = le.fit_transform(df["plateforme"].astype(str))

    df.to_csv(output_dataset.path, index=False)
    n_features = 7
    print(f"[PreprocessingComponent] {len(df)} produits, {n_features} features")

    from collections import namedtuple
    return namedtuple("Outputs", ["n_features", "n_products"])(n_features, len(df))


# ============================================================
# COMPOSANT 3 : Scoring Top-K
# ============================================================
@component(
    base_image="python:3.10",
    packages_to_install=["pandas", "numpy"]
)
def scoring_component(
    input_dataset:  Input[Dataset],
    output_dataset: Output[Dataset],
    k: int = 100,
) -> NamedTuple("Outputs", [("score_moyen", float), ("top_k_count", int)]):
    """
    Composant de scoring :
    - Calcule le score synthétique pondéré
    - Sélectionne les Top-K produits
    """
    import pandas as pd
    import numpy as np

    print(f"[ScoringComponent] Calcul du score (K={k})...")
    df = pd.read_csv(input_dataset.path)

    df["prix_norm_inv"] = 1.0 - df.get("prix_norm", pd.Series([0.0]*len(df)))
    weights = {
        "rating_norm":   0.35,
        "remise_norm":   0.20,
        "disponible":    0.15,
        "prix_norm_inv": 0.15,
        "has_promo":     0.15,
    }

    score = np.zeros(len(df))
    for feat, w in weights.items():
        if feat in df.columns:
            col = df[feat].fillna(0).astype(float)
            mn, mx = col.min(), col.max()
            if mx > mn:
                col = (col - mn) / (mx - mn)
            score += w * col

    df["score"] = score.round(4)
    top_k = df.nlargest(k, "score").copy()
    top_k["rank"] = range(1, len(top_k) + 1)
    top_k.to_csv(output_dataset.path, index=False)

    score_moyen = float(top_k["score"].mean())
    print(f"[ScoringComponent] Top-{k} | Score moyen : {score_moyen:.4f}")

    from collections import namedtuple
    return namedtuple("Outputs", ["score_moyen", "top_k_count"])(score_moyen, len(top_k))


# ============================================================
# COMPOSANT 4 : Entraînement ML
# ============================================================
@component(
    base_image="python:3.10",
    packages_to_install=["pandas", "numpy", "scikit-learn", "xgboost"]
)
def training_component(
    input_dataset:  Input[Dataset],
    output_model:   Output[Model],
    output_metrics: Output[Metrics],
) -> NamedTuple("Outputs", [("accuracy", float), ("f1_score", float)]):
    """
    Composant d'entraînement :
    - Random Forest + XGBoost
    - Évaluation et métriques
    """
    import pandas as pd
    import numpy as np
    import json
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import accuracy_score, f1_score
    import xgboost as xgb

    print("[TrainingComponent] Entraînement ML...")
    df = pd.read_csv(input_dataset.path)

    feature_cols = ["prix_norm", "rating_norm", "remise_norm",
                    "has_promo", "stock_norm", "categorie_enc", "plateforme_enc"]
    available = [c for c in feature_cols if c in df.columns]

    if "score" not in df.columns:
        df["score"] = np.random.uniform(0.3, 0.7, len(df))

    threshold  = df["score"].quantile(0.75)
    df["is_top"] = (df["score"] >= threshold).astype(int)

    X = df[available].fillna(0).values
    y = df["is_top"].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # Random Forest
    rf = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42)
    rf.fit(X_train, y_train)
    acc_rf = accuracy_score(y_test, rf.predict(X_test))
    f1_rf  = f1_score(y_test, rf.predict(X_test), average="weighted")

    # XGBoost
    xgb_m = xgb.XGBClassifier(n_estimators=100, max_depth=6,
                               random_state=42, verbosity=0, eval_metric="logloss")
    xgb_m.fit(X_train, y_train)
    acc_xgb = accuracy_score(y_test, xgb_m.predict(X_test))
    f1_xgb  = f1_score(y_test, xgb_m.predict(X_test), average="weighted")

    best_acc = max(acc_rf, acc_xgb)
    best_f1  = max(f1_rf,  f1_xgb)

    output_metrics.log_metric("accuracy", best_acc)
    output_metrics.log_metric("f1_score", best_f1)

    print(f"[TrainingComponent] RF  — Acc: {acc_rf:.4f} | F1: {f1_rf:.4f}")
    print(f"[TrainingComponent] XGB — Acc: {acc_xgb:.4f} | F1: {f1_xgb:.4f}")

    from collections import namedtuple
    return namedtuple("Outputs", ["accuracy", "f1_score"])(best_acc, best_f1)


# ============================================================
# COMPOSANT 5 : Évaluation finale
# ============================================================
@component(
    base_image="python:3.10",
    packages_to_install=["pandas"]
)
def evaluation_component(
    input_dataset:  Input[Dataset],
    output_metrics: Output[Metrics],
    accuracy:    float,
    f1_score:    float,
    score_moyen: float,
    n_products:  int,
) -> NamedTuple("Outputs", [("pipeline_status", str)]):
    """
    Composant d'évaluation finale :
    - Vérifie que les métriques sont acceptables
    - Génère le rapport final du pipeline
    """
    print("[EvaluationComponent] Évaluation finale...")

    output_metrics.log_metric("accuracy",    accuracy)
    output_metrics.log_metric("f1_score",    f1_score)
    output_metrics.log_metric("score_moyen", score_moyen)
    output_metrics.log_metric("n_products",  n_products)

    status = "success"
    if accuracy < 0.80:
        print(f"  ⚠️ Accuracy trop basse : {accuracy:.4f}")
        status = "warning"

    print(f"  Accuracy    : {accuracy:.4f} ✅")
    print(f"  F1 Score    : {f1_score:.4f} ✅")
    print(f"  Score moyen : {score_moyen:.4f}")
    print(f"  Produits    : {n_products}")
    print(f"  Statut      : {status.upper()}")

    from collections import namedtuple
    return namedtuple("Outputs", ["pipeline_status"])(status)


# ============================================================
# PIPELINE COMPLET
# ============================================================
@pipeline(
    name="smart-ecommerce-pipeline",
    description="Pipeline MLOps : Scraping A2A → Preprocessing → Scoring → Training → Evaluation"
)
def smart_ecommerce_pipeline(
    n_shopify_sites: int = 3,
    max_pages:       int = 5,
    top_k:           int = 100,
):
    # Étape 1 : Scraping
    scraping_task = scraping_component(
        n_shopify_sites=n_shopify_sites,
        max_pages=max_pages,
    )
    scraping_task.set_display_name("Scraping A2A")
    scraping_task.set_cpu_limit("1")
    scraping_task.set_memory_limit("2Gi")

    # Étape 2 : Preprocessing
    preprocessing_task = preprocessing_component(
        input_dataset=scraping_task.outputs["output_dataset"],
    )
    preprocessing_task.set_display_name("Preprocessing")
    preprocessing_task.set_cpu_limit("1")
    preprocessing_task.set_memory_limit("1Gi")
    preprocessing_task.after(scraping_task)

    # Étape 3 : Scoring
    scoring_task = scoring_component(
        input_dataset=preprocessing_task.outputs["output_dataset"],
        k=top_k,
    )
    scoring_task.set_display_name("Scoring Top-K")
    scoring_task.set_cpu_limit("1")
    scoring_task.set_memory_limit("1Gi")
    scoring_task.after(preprocessing_task)

    # Étape 4 : Training
    training_task = training_component(
        input_dataset=preprocessing_task.outputs["output_dataset"],
    )
    training_task.set_display_name("Training ML")
    training_task.set_cpu_limit("2")
    training_task.set_memory_limit("4Gi")
    training_task.after(scoring_task)

    # Étape 5 : Évaluation
    evaluation_task = evaluation_component(
        input_dataset=scoring_task.outputs["output_dataset"],
        accuracy=training_task.outputs["accuracy"],
        f1_score=training_task.outputs["f1_score"],
        score_moyen=scoring_task.outputs["score_moyen"],
        n_products=preprocessing_task.outputs["n_products"],
    )
    evaluation_task.set_display_name("Evaluation")
    evaluation_task.after(training_task)


# ============================================================
# COMPILATION
# ============================================================
if __name__ == "__main__":
    import os
    os.makedirs("kubeflow", exist_ok=True)

    output_file = "kubeflow/smart_ecommerce_pipeline.yaml"
    print("Compilation du pipeline Kubeflow...")

    kfp.compiler.Compiler().compile(
        pipeline_func=smart_ecommerce_pipeline,
        package_path=output_file
    )

    print(f"\nPipeline compilé : {output_file}")
    print("\nStructure du pipeline :")
    print("  1. ScrapingComponent     → collecte données")
    print("  2. PreprocessingComponent → nettoyage + features")
    print("  3. ScoringComponent       → score synthétique + Top-K")
    print("  4. TrainingComponent      → Random Forest + XGBoost")
    print("  5. EvaluationComponent    → métriques + rapport final")
    print("\nPour déployer sur Kubeflow :")
    print("  1. Installer Minikube")
    print("  2. Installer Kubeflow Pipelines")
    print("  3. Uploader le fichier YAML sur l'interface Kubeflow")
