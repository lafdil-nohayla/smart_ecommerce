"""
llm/report_generator.py
------------------------
Génération automatique de rapports d'analyse avec LLM.
"""

import os
import json
import pandas as pd
from groq import Groq
from datetime import datetime

MODEL = "llama-3.1-8b-instant"


def get_client():
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY non définie !")
    return Groq(api_key=api_key)


def generate_trend_report(client: Groq, df: pd.DataFrame) -> str:
    """Génère un rapport de tendances du marché."""
    stats = {
        "total_produits":   len(df),
        "prix_moyen":       round(df["prix"].mean(), 2) if "prix" in df.columns else 0,
        "top_categories":   df["categorie"].value_counts().head(5).to_dict() if "categorie" in df.columns else {},
        "top_boutiques":    df["shop"].value_counts().head(3).to_dict() if "shop" in df.columns else {},
        "avec_promo":       int(df["prix_promo"].notna().sum()) if "prix_promo" in df.columns else 0,
        "prix_max":         df["prix"].max() if "prix" in df.columns else 0,
        "prix_min":         df["prix"].min() if "prix" in df.columns else 0,
    }

    prompt = f"""Tu es un analyste e-commerce expert. Analyse ces données de marché et génère un rapport de tendances professionnel en français.

Données du marché :
- Total produits analysés : {stats['total_produits']}
- Prix moyen : ${stats['prix_moyen']}
- Prix min/max : ${stats['prix_min']} / ${stats['prix_max']}
- Produits avec promotion : {stats['avec_promo']}
- Top catégories : {stats['top_categories']}
- Top boutiques : {stats['top_boutiques']}

Génère un rapport structuré avec :
1. Résumé exécutif (2 phrases)
2. Tendances clés (3 points)
3. Opportunités identifiées (2 points)
4. Recommandations stratégiques (2 points)

Sois concis et professionnel."""

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
            temperature=0.6
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Erreur génération rapport : {e}"


def generate_competitive_analysis(client: Groq, df: pd.DataFrame) -> str:
    """Génère une analyse concurrentielle entre boutiques."""
    if "shop" not in df.columns or "prix" not in df.columns:
        return "Données insuffisantes pour l'analyse concurrentielle."

    shop_stats = df.groupby("shop").agg(
        nb_produits=("nom", "count"),
        prix_moyen=("prix", "mean"),
        rating_moyen=("rating", "mean")
    ).round(2).to_dict("index")

    prompt = f"""Tu es un analyste concurrentiel e-commerce. Analyse la compétition entre ces boutiques en ligne :

{json.dumps(shop_stats, indent=2, ensure_ascii=False)}

Génère une analyse concurrentielle courte en français avec :
1. Leader du marché et pourquoi
2. Positionnement prix de chaque boutique
3. Recommandation pour se différencier

Sois direct et analytique (max 200 mots)."""

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=300,
            temperature=0.5
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Erreur analyse concurrentielle : {e}"


def generate_full_report(df_path: str = "data/products_scored.csv",
                         top_k_path: str = "data/top_k_products.csv") -> dict:
    """Génère le rapport complet LLM."""
    print(f"\n{'='*60}")
    print("  MODULE LLM — Génération de Rapports")
    print(f"{'='*60}")

    client = get_client()
    df     = pd.read_csv(df_path, encoding="utf-8-sig")
    top_k  = pd.read_csv(top_k_path, encoding="utf-8-sig")

    # 1. Rapport de tendances
    print("\n[LLM] Génération du rapport de tendances...")
    trend_report = generate_trend_report(client, df)

    # 2. Analyse concurrentielle
    print("[LLM] Génération de l'analyse concurrentielle...")
    competitive = generate_competitive_analysis(client, df)

    # 3. Résumé Top-K
    print("[LLM] Génération du résumé Top-K...")
    top_summary_prompt = f"""Résume en 3 phrases pourquoi ces produits sont les meilleurs selon notre analyse ML :
Top 5 produits : {top_k[['nom','categorie','prix','score']].head(5).to_string()}
Réponds en français de façon professionnelle."""

    try:
        top_response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": top_summary_prompt}],
            max_tokens=150
        )
        top_summary = top_response.choices[0].message.content.strip()
    except Exception as e:
        top_summary = f"Erreur : {e}"

    report = {
        "timestamp":              datetime.now().strftime("%d/%m/%Y %H:%M"),
        "rapport_tendances":      trend_report,
        "analyse_concurrentielle": competitive,
        "resume_top_k":           top_summary,
    }

    # Sauvegarder
    output_path = "data/llm_report.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    # Afficher
    print(f"\n{'='*60}")
    print("  RAPPORT DE TENDANCES")
    print(f"{'='*60}")
    print(trend_report)

    print(f"\n{'='*60}")
    print("  ANALYSE CONCURRENTIELLE")
    print(f"{'='*60}")
    print(competitive)

    print(f"\n{'='*60}")
    print("  RÉSUMÉ TOP-K")
    print(f"{'='*60}")
    print(top_summary)

    print(f"\n[LLM] Rapport sauvegardé : {output_path}")
    return report


if __name__ == "__main__":
    generate_full_report()
