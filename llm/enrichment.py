"""
llm/enrichment.py
-----------------
Enrichissement automatique des descriptions produits avec LLM (Groq/LLaMA3).
"""

import os
import time
import pandas as pd
from groq import Groq

# Modèle LLM
MODEL = "llama-3.1-8b-instant"

def get_client():
    """Initialise le client Groq."""
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY non définie !")
    return Groq(api_key=api_key)


def enrich_description(client: Groq, product: dict) -> str:
    """
    Génère une description enrichie pour un produit via LLM.
    """
    nom       = product.get("nom", "")
    categorie = product.get("categorie", "")
    prix      = product.get("prix", "")
    marque    = product.get("marque", "")
    desc      = product.get("description", "")

    prompt = f"""Tu es un expert en e-commerce. Génère une description produit professionnelle et attrayante en français.

Produit : {nom}
Catégorie : {categorie}
Marque : {marque}
Prix : ${prix}
Description originale : {desc[:200] if desc else "Non disponible"}

Génère une description courte (2-3 phrases) qui met en valeur ce produit pour un client potentiel.
Réponds UNIQUEMENT avec la description, sans introduction ni explication."""

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=150,
            temperature=0.7
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Erreur enrichissement : {e}"


def generate_marketing_recommendation(client: Groq, product: dict) -> str:
    """
    Génère une recommandation marketing pour un produit Top-K.
    """
    prompt = f"""Tu es un expert en marketing digital. Pour ce produit eCommerce :

Nom : {product.get('nom', '')}
Catégorie : {product.get('categorie', '')}
Prix : ${product.get('prix', '')}
Score : {product.get('score', '')}
Boutique : {product.get('shop', '')}

Génère une recommandation marketing courte (2 phrases) pour booster les ventes.
Réponds UNIQUEMENT avec la recommandation."""

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=100,
            temperature=0.8
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Erreur : {e}"


def enrich_top_products(top_k_path: str = "data/top_k_products.csv",
                        n_products: int = 10) -> pd.DataFrame:
    """
    Enrichit les N meilleurs produits avec des descriptions et recommandations LLM.
    """
    print(f"\n{'='*60}")
    print("  MODULE LLM — Enrichissement des Top Produits")
    print(f"{'='*60}")

    client = get_client()
    df = pd.read_csv(top_k_path, encoding="utf-8-sig")
    df_top = df.head(n_products).copy()

    print(f"\n[LLM] Enrichissement de {len(df_top)} produits...")
    print(f"[LLM] Modèle : {MODEL}")

    descriptions_enrichies = []
    recommandations = []

    for i, row in df_top.iterrows():
        print(f"  [{i+1}/{len(df_top)}] {row.get('nom', '')[:40]}...")

        # Description enrichie
        desc = enrich_description(client, row.to_dict())
        descriptions_enrichies.append(desc)

        # Recommandation marketing
        reco = generate_marketing_recommendation(client, row.to_dict())
        recommandations.append(reco)

        time.sleep(0.5)  # Éviter le rate limiting

    df_top["description_llm"]   = descriptions_enrichies
    df_top["recommandation_llm"] = recommandations

    # Sauvegarder
    output_path = "data/top_k_enriched.csv"
    df_top.to_csv(output_path, index=False, encoding="utf-8-sig")
    print(f"\n[LLM] Dataset enrichi sauvegardé : {output_path}")

    # Afficher un aperçu
    print(f"\n{'='*60}")
    print("  APERÇU DES ENRICHISSEMENTS")
    print(f"{'='*60}")
    for _, row in df_top.head(3).iterrows():
        print(f"\n  Produit : {row.get('nom', '')}")
        print(f"  Description LLM : {row.get('description_llm', '')}")
        print(f"  Recommandation  : {row.get('recommandation_llm', '')}")
        print(f"  {'-'*50}")

    return df_top


if __name__ == "__main__":
    enrich_top_products(n_products=10)
