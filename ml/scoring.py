"""
ml/scoring.py
-------------
Scoring synthétique et sélection Top-K produits.
Le score combine : rating, prix, remise, disponibilité, popularité.
"""

import pandas as pd
import numpy as np
import os


WEIGHTS = {
    "rating_norm":      0.35,
    "remise_norm":      0.20,
    "disponible":       0.15,
    "popularite_norm":  0.15,
    "prix_norm_inv":    0.15,
}


def compute_score(df: pd.DataFrame) -> pd.DataFrame:
    print("[Scoring] Calcul du score synthétique...")
    df = df.copy()
    df["prix_norm_inv"] = 1.0 - df["prix_norm"].fillna(0)

    score = np.zeros(len(df))
    for feature, weight in WEIGHTS.items():
        if feature in df.columns:
            col = df[feature].fillna(0).astype(float)
            col_min, col_max = col.min(), col.max()
            if col_max > col_min:
                col = (col - col_min) / (col_max - col_min)
            score += weight * col

    df["score"] = score.round(4)
    print(f"  Score moyen : {df['score'].mean():.4f}")
    print(f"  Score max   : {df['score'].max():.4f}")
    print(f"  Score min   : {df['score'].min():.4f}")
    return df


def select_top_k(df: pd.DataFrame, k: int = 100) -> pd.DataFrame:
    print(f"\n[Scoring] Sélection Top-{k} produits...")
    top_k = df.nlargest(k, "score").reset_index(drop=True)
    top_k["rank"] = top_k.index + 1
    print(f"  Score moyen Top-{k} : {top_k['score'].mean():.4f}")
    print(f"  Plateformes : {top_k['plateforme'].value_counts().to_dict()}")
    print(f"  Catégories  : {top_k['categorie'].nunique()} catégories représentées")
    return top_k


def select_top_k_by_category(df: pd.DataFrame, k_per_cat: int = 5) -> pd.DataFrame:
    print(f"\n[Scoring] Top-{k_per_cat} par catégorie...")
    frames = []
    for cat, group in df.groupby("categorie"):
        top = group.nlargest(min(k_per_cat, len(group)), "score").copy()
        top["rank_in_category"] = range(1, len(top) + 1)
        frames.append(top)
    top_by_cat = pd.concat(frames).reset_index(drop=True)
    print(f"  {len(top_by_cat)} produits sélectionnés sur {df['categorie'].nunique()} catégories")
    return top_by_cat


def scoring_pipeline(df: pd.DataFrame, k: int = 100) -> tuple:
    df = compute_score(df)
    top_k = select_top_k(df, k=k)
    top_by_cat = select_top_k_by_category(df, k_per_cat=5)

    os.makedirs("data", exist_ok=True)
    top_k.to_csv("data/top_k_products.csv", index=False, encoding="utf-8-sig")
    top_by_cat.to_csv("data/top_k_by_category.csv", index=False, encoding="utf-8-sig")
    df.to_csv("data/products_scored.csv", index=False, encoding="utf-8-sig")

    print("\n[Scoring] Fichiers sauvegardés :")
    print("  data/products_scored.csv")
    print("  data/top_k_products.csv")
    print("  data/top_k_by_category.csv")

    print(f"\n{'='*70}")
    print(f"  TOP 10 PRODUITS")
    print(f"{'='*70}")
    cols = ["rank", "nom", "categorie", "prix", "rating", "score", "shop"]
    available = [c for c in cols if c in top_k.columns]
    print(top_k[available].head(10).to_string(index=False))

    return df, top_k, top_by_cat


if __name__ == "__main__":
    from ml.preprocessing import preprocess_pipeline
    df = preprocess_pipeline()
    scoring_pipeline(df, k=100)
