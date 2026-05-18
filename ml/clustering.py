"""
ml/clustering.py
----------------
Clustering non supervisé des produits.
Modèles : KMeans + DBSCAN
Visualisation : PCA 2D
"""

import pandas as pd
import numpy as np
import os
import json
from sklearn.cluster import KMeans, DBSCAN
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def prepare_clustering_data(df: pd.DataFrame) -> tuple:
    feature_cols = [
        "prix_norm", "rating_norm", "popularite_norm",
        "remise_norm", "has_promo", "disponible",
        "desc_length_norm", "stock_norm"
    ]
    available = [c for c in feature_cols if c in df.columns]
    X = df[available].fillna(0).values
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    return X_scaled, available


def run_kmeans(X: np.ndarray, df: pd.DataFrame, n_clusters: int = 4) -> tuple:
    print(f"\n[Clustering] KMeans (k={n_clusters})...")
    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = kmeans.fit_predict(X)
    sil_score = silhouette_score(X, labels)
    print(f"  Silhouette Score : {sil_score:.4f}")

    df = df.copy()
    df["cluster_kmeans"] = labels

    print("\n  Profil des clusters KMeans :")
    summary = df.groupby("cluster_kmeans").agg(
        {"prix": "mean", "rating": "mean", "score": "mean", "nom": "count"}
    ).round(2)
    summary.columns = ["Prix moyen", "Rating moyen", "Score moyen", "Nb produits"]
    print(summary.to_string())

    cluster_names = _name_clusters(df, "cluster_kmeans")
    df["cluster_kmeans_name"] = df["cluster_kmeans"].map(cluster_names)
    return df, labels, sil_score, cluster_names


def run_dbscan(X: np.ndarray, df: pd.DataFrame, eps: float = 0.8, min_samples: int = 10) -> tuple:
    print(f"\n[Clustering] DBSCAN (eps={eps}, min_samples={min_samples})...")
    dbscan = DBSCAN(eps=eps, min_samples=min_samples)
    labels = dbscan.fit_predict(X)
    n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
    n_noise = (labels == -1).sum()
    print(f"  Clusters trouvés : {n_clusters}")
    print(f"  Points bruit     : {n_noise} ({n_noise/len(labels)*100:.1f}%)")

    sil_score = 0
    if n_clusters > 1:
        mask = labels != -1
        if mask.sum() > 1:
            sil_score = silhouette_score(X[mask], labels[mask])
            print(f"  Silhouette Score : {sil_score:.4f}")

    df = df.copy()
    df["cluster_dbscan"] = labels
    return df, labels, sil_score


def visualize_clusters_pca(X, labels_kmeans, labels_dbscan, cluster_names):
    print("\n[Clustering] Génération visualisation PCA...")
    pca = PCA(n_components=2, random_state=42)
    X_pca = pca.fit_transform(X)
    var_explained = pca.explained_variance_ratio_.sum() * 100

    os.makedirs("data/plots", exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    fig.suptitle(f"Clustering — PCA 2D ({var_explained:.1f}% variance)", fontsize=13, fontweight="bold")

    colors_k = plt.cm.Set1(np.linspace(0, 1, len(set(labels_kmeans))))
    for i, cid in enumerate(sorted(set(labels_kmeans))):
        mask = labels_kmeans == cid
        name = cluster_names.get(cid, f"Cluster {cid}")
        axes[0].scatter(X_pca[mask, 0], X_pca[mask, 1], c=[colors_k[i]], label=name, alpha=0.6, s=10)
    axes[0].set_title("KMeans Clustering")
    axes[0].set_xlabel("PCA 1")
    axes[0].set_ylabel("PCA 2")
    axes[0].legend(fontsize=8)
    axes[0].grid(True, alpha=0.3)

    unique_labels = sorted(set(labels_dbscan))
    colors_d = plt.cm.Set2(np.linspace(0, 1, len(unique_labels)))
    for i, cid in enumerate(unique_labels):
        mask = labels_dbscan == cid
        label = "Bruit" if cid == -1 else f"Cluster {cid}"
        color = "black" if cid == -1 else colors_d[i]
        axes[1].scatter(X_pca[mask, 0], X_pca[mask, 1], c=[color], label=label, alpha=0.5, s=10)
    axes[1].set_title("DBSCAN Clustering")
    axes[1].set_xlabel("PCA 1")
    axes[1].set_ylabel("PCA 2")
    axes[1].legend(fontsize=8)
    axes[1].grid(True, alpha=0.3)

    plt.tight_layout()
    path = "data/plots/clustering_pca.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Graphique sauvegardé : {path}")


def _name_clusters(df, col):
    names = {}
    summary = df.groupby(col).agg({"prix": "mean", "rating": "mean", "score": "mean"})
    for cid, row in summary.iterrows():
        if row["score"] >= summary["score"].quantile(0.75):
            names[cid] = f"Premium ({cid})"
        elif row["prix"] <= summary["prix"].quantile(0.25):
            names[cid] = f"Budget ({cid})"
        elif row["rating"] >= summary["rating"].quantile(0.75):
            names[cid] = f"Bien note ({cid})"
        else:
            names[cid] = f"Standard ({cid})"
    return names


def clustering_pipeline(df: pd.DataFrame) -> tuple:
    print("\n" + "="*60)
    print("  CLUSTERING NON SUPERVISÉ")
    print("="*60)

    X_scaled, _ = prepare_clustering_data(df)
    df, labels_kmeans, sil_kmeans, cluster_names = run_kmeans(X_scaled, df, n_clusters=4)
    df, labels_dbscan, sil_dbscan = run_dbscan(X_scaled, df, eps=0.8, min_samples=10)
    visualize_clusters_pca(X_scaled, labels_kmeans, labels_dbscan, cluster_names)

    df.to_csv("data/products_clustered.csv", index=False, encoding="utf-8-sig")

    results = {
        "kmeans": {
            "n_clusters": 4,
            "silhouette_score": round(sil_kmeans, 4),
            "cluster_names": {str(k): v for k, v in cluster_names.items()}
        },
        "dbscan": {
            "eps": 0.8,
            "min_samples": 10,
            "silhouette_score": round(sil_dbscan, 4),
            "n_clusters": int(len(set(labels_dbscan)) - (1 if -1 in labels_dbscan else 0))
        }
    }

    with open("data/clustering_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print("\n  Résultats sauvegardés :")
    print("  data/products_clustered.csv")
    print("  data/clustering_results.json")
    print("  data/plots/clustering_pca.png")
    return results, df


if __name__ == "__main__":
    from ml.preprocessing import preprocess_pipeline
    from ml.scoring import scoring_pipeline
    df = preprocess_pipeline()
    df, _, _ = scoring_pipeline(df)
    clustering_pipeline(df)
