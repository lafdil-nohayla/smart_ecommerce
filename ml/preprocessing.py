"""
ml/preprocessing.py
-------------------
Nettoyage avancé et feature engineering du dataset produits.
Prépare les données pour les modèles ML.
"""

import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder, MinMaxScaler
import os, sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def load_dataset(path: str = "data/products_raw.csv") -> pd.DataFrame:
    """Charge le dataset brut."""
    df = pd.read_csv(path, encoding="utf-8-sig")
    print(f"Dataset chargé : {len(df)} produits, {df.shape[1]} colonnes")
    return df


def clean_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """Nettoyage avancé du dataset."""
    print("\n--- Nettoyage ---")

    # Supprimer les doublons
    before = len(df)
    df = df.drop_duplicates(subset=["nom", "shop"]).reset_index(drop=True)
    print(f"Doublons supprimés : {before - len(df)}")

    # Supprimer les produits sans nom
    df = df[df["nom"].notna() & (df["nom"] != "")].reset_index(drop=True)

    # Nettoyer les prix aberrants
    df = df[df["prix"].notna()].reset_index(drop=True)
    df = df[df["prix"] >= 0].reset_index(drop=True)

    # Remplacer prix = 0 par la médiane de la catégorie
    median_prix = df[df["prix"] > 0]["prix"].median()
    df.loc[df["prix"] == 0, "prix"] = median_prix

    # Plafonner les prix aberrants (> 99ème percentile)
    p99 = df["prix"].quantile(0.99)
    df.loc[df["prix"] > p99, "prix"] = p99

    # Remplir les valeurs manquantes
    df["rating"]     = df["rating"].fillna(df["rating"].median())
    df["nb_reviews"] = df["nb_reviews"].fillna(0)
    df["stock"]      = df["stock"].fillna(0)
    df["disponible"] = df["disponible"].fillna(False)
    df["categorie"]  = df["categorie"].fillna("Uncategorized")
    df["marque"]     = df["marque"].fillna("Unknown")
    df["plateforme"] = df["plateforme"].fillna("Unknown")
    df["remise"]     = df["remise"].fillna(0)

    print(f"Dataset après nettoyage : {len(df)} produits")
    return df


def feature_engineering(df: pd.DataFrame) -> pd.DataFrame:
    """Crée de nouvelles features utiles pour le ML."""
    print("\n--- Feature Engineering ---")

    # Feature 1 : a une promotion
    df["has_promo"] = (df["prix_promo"].notna() & (df["prix_promo"] > 0)).astype(int)

    # Feature 2 : taux de remise normalisé (0-1)
    df["remise_norm"] = df["remise"].fillna(0) / 100.0
    df["remise_norm"] = df["remise_norm"].clip(0, 1)

    # Feature 3 : score de popularité basé sur reviews
    max_reviews = df["nb_reviews"].max()
    if max_reviews > 0:
        df["popularite"] = df["nb_reviews"] / max_reviews
    else:
        df["popularite"] = 0.0

    # Feature 4 : catégorie encodée
    le_cat = LabelEncoder()
    df["categorie_enc"] = le_cat.fit_transform(df["categorie"].astype(str))

    # Feature 5 : plateforme encodée
    le_plat = LabelEncoder()
    df["plateforme_enc"] = le_plat.fit_transform(df["plateforme"].astype(str))

    # Feature 6 : disponibilité numérique
    df["disponible_num"] = df["disponible"].astype(int)

    # Feature 7 : longueur du nom (proxy de richesse description)
    df["nom_length"] = df["nom"].astype(str).apply(len)

    # Feature 8 : prix normalisé (0-1)
    scaler = MinMaxScaler()
    df["prix_norm"] = scaler.fit_transform(df[["prix"]])

    # Feature 9 : rating normalisé (0-1)
    df["rating_norm"] = df["rating"].fillna(0) / 5.0

    # Feature 10 : stock normalisé
    max_stock = df["stock"].max()
    if max_stock > 0:
        df["stock_norm"] = df["stock"] / max_stock
    else:
        df["stock_norm"] = 0.0

    print("Features créées : has_promo, remise_norm, popularite, categorie_enc,")
    print("                  plateforme_enc, disponible_num, nom_length,")
    print("                  prix_norm, rating_norm, stock_norm")
    return df


def get_feature_columns() -> list:
    """Retourne la liste des colonnes features pour le ML."""
    return [
        "prix_norm", "rating_norm", "remise_norm",
        "popularite", "disponible_num", "has_promo",
        "stock_norm", "categorie_enc", "plateforme_enc",
        "nom_length"
    ]


def prepare_ml_dataset(path: str = "data/products_raw.csv") -> pd.DataFrame:
    """Pipeline complet de préparation des données ML."""
    df = load_dataset(path)
    df = clean_dataset(df)
    df = feature_engineering(df)
    os.makedirs("data", exist_ok=True)
    df.to_csv("data/products_ml.csv", index=False, encoding="utf-8-sig")
    print(f"\nDataset ML sauvegardé : data/products_ml.csv ({len(df)} produits)")
    return df


if __name__ == "__main__":
    df = prepare_ml_dataset()
    print("\nAperçu des features :")
    print(df[get_feature_columns()].describe().round(3))
