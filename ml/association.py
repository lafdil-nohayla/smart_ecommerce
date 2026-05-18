"""
ml/association.py
-----------------
Règles d'association entre catégories de produits.
Algorithme : Apriori (mlxtend)
Métriques : support, confidence, lift
"""

import pandas as pd
import numpy as np
import os
import json
from mlxtend.frequent_patterns import apriori, association_rules
from mlxtend.preprocessing import TransactionEncoder


def prepare_transactions(df: pd.DataFrame) -> list:
    """
    Prépare les transactions pour l'algorithme Apriori.
    Chaque boutique = une transaction contenant ses catégories.
    """
    print("[Association] Préparation des transactions...")

    # Grouper les catégories par boutique
    transactions = (
        df.groupby("shop")["categorie"]
        .apply(lambda x: list(x.unique()))
        .tolist()
    )

    # Filtrer les transactions vides ou trop courtes
    transactions = [t for t in transactions if len(t) >= 2]
    print(f"  Transactions valides : {len(transactions)}")

    # Statistiques
    lengths = [len(t) for t in transactions]
    print(f"  Taille moy transaction : {np.mean(lengths):.1f} catégories")
    print(f"  Taille max transaction : {max(lengths)} catégories")

    return transactions


def prepare_product_transactions(df: pd.DataFrame, min_products: int = 5) -> list:
    """
    Alternative : transactions par catégorie contenant des produits similaires.
    Chaque catégorie = une transaction de tags/mots-clés.
    """
    # Utiliser les tags comme items
    transactions = []
    for _, row in df.iterrows():
        tags = str(row.get("tags", ""))
        categorie = str(row.get("categorie", ""))
        items = []
        if tags and tags != "nan":
            items = [t.strip() for t in tags.split(",") if t.strip()]
        if categorie and categorie != "nan":
            items.append(f"cat:{categorie}")
        if len(items) >= 2:
            transactions.append(items)
    return transactions


def run_apriori(transactions: list, min_support: float = 0.1,
                min_confidence: float = 0.5) -> pd.DataFrame:
    """Applique l'algorithme Apriori et génère les règles d'association."""
    print(f"\n[Association] Apriori (support≥{min_support}, confidence≥{min_confidence})...")

    try:
        # Encoder les transactions
        te = TransactionEncoder()
        te_array = te.fit_transform(transactions)
        df_encoded = pd.DataFrame(te_array, columns=te.columns_)

        # Fréquents itemsets
        frequent_itemsets = apriori(
            df_encoded,
            min_support=min_support,
            use_colnames=True,
            max_len=3
        )

        if len(frequent_itemsets) == 0:
            print("  Aucun itemset fréquent trouvé. Réduction du seuil...")
            frequent_itemsets = apriori(
                df_encoded,
                min_support=min_support / 2,
                use_colnames=True,
                max_len=3
            )

        print(f"  Itemsets fréquents : {len(frequent_itemsets)}")

        if len(frequent_itemsets) == 0:
            return pd.DataFrame()

        # Générer les règles
        rules = association_rules(
            frequent_itemsets,
            metric="confidence",
            min_threshold=min_confidence,
            num_itemsets=len(frequent_itemsets)
        )

        if len(rules) == 0:
            print("  Aucune règle générée avec ce seuil.")
            return pd.DataFrame()

        rules = rules.sort_values("lift", ascending=False).reset_index(drop=True)

        print(f"  Règles générées : {len(rules)}")
        print(f"\n  Top 10 règles (par lift) :")
        print(f"  {'Antécédent':<30} → {'Conséquent':<30} {'Support':>8} {'Confidence':>10} {'Lift':>8}")
        print(f"  {'-'*90}")

        for _, row in rules.head(10).iterrows():
            ant = ", ".join(list(row["antecedents"]))[:28]
            cons = ", ".join(list(row["consequents"]))[:28]
            print(f"  {ant:<30} → {cons:<30} {row['support']:>8.3f} {row['confidence']:>10.3f} {row['lift']:>8.3f}")

        return rules

    except Exception as e:
        print(f"  Erreur Apriori : {e}")
        return pd.DataFrame()


def association_pipeline(df: pd.DataFrame) -> dict:
    """Pipeline complet de règles d'association."""
    print("\n" + "="*60)
    print("  RÈGLES D'ASSOCIATION")
    print("="*60)

    results = {}

    # Méthode 1 : transactions par boutique (catégories)
    print("\n--- Méthode 1 : Catégories par boutique ---")
    transactions_shop = prepare_transactions(df)
    rules_shop = run_apriori(transactions_shop, min_support=0.1, min_confidence=0.3)

    if len(rules_shop) > 0:
        results["shop_category_rules"] = len(rules_shop)
        rules_shop.to_csv("data/association_rules_shop.csv", index=False, encoding="utf-8-sig")
        print(f"\n  Sauvegardé : data/association_rules_shop.csv")

    # Méthode 2 : transactions par tags produits
    print("\n--- Méthode 2 : Tags produits ---")
    transactions_tags = prepare_product_transactions(df)
    if transactions_tags:
        print(f"  Transactions tags : {len(transactions_tags)}")
        rules_tags = run_apriori(transactions_tags, min_support=0.05, min_confidence=0.3)
        if len(rules_tags) > 0:
            results["tag_rules"] = len(rules_tags)
            rules_tags.to_csv("data/association_rules_tags.csv", index=False, encoding="utf-8-sig")
            print(f"\n  Sauvegardé : data/association_rules_tags.csv")

    # Résumé
    summary = {
        "transactions_boutiques": len(transactions_shop),
        "transactions_tags":      len(transactions_tags) if transactions_tags else 0,
        "regles_boutiques":       len(rules_shop) if len(rules_shop) > 0 else 0,
    }

    with open("data/association_results.json", "w") as f:
        json.dump(summary, f, indent=2)

    print("\n  Résultats sauvegardés : data/association_results.json")
    return summary


if __name__ == "__main__":
    from ml.preprocessing import preprocess_pipeline
    from ml.scoring import scoring_pipeline
    df = preprocess_pipeline()
    df, _, _ = scoring_pipeline(df)
    association_pipeline(df)
