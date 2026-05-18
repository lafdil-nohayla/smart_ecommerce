"""
llm/pipeline.py
---------------
Orchestrateur du module LLM complet.
Lance : enrichissement → rapport → chatbot démo
"""

import os
from datetime import datetime


def run_llm_pipeline():
    """Lance le pipeline LLM complet."""
    print("\n" + "=" * 60)
    print("  Smart eCommerce — Module LLM (Groq/LLaMA3)")
    print(f"  Démarré le : {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    print("=" * 60)

    # Vérifier la clé API
    if not os.environ.get("GROQ_API_KEY"):
        print("[ERREUR] GROQ_API_KEY non définie !")
        print("Lance : export GROQ_API_KEY='ta_clé'")
        return

    # ── Étape 1 : Enrichissement des descriptions ─────────────
    print("\n>>> ÉTAPE 1 : Enrichissement des Top Produits")
    from llm.enrichment import enrich_top_products
    df_enriched = enrich_top_products(n_products=10)

    # ── Étape 2 : Génération de rapports ──────────────────────
    print("\n>>> ÉTAPE 2 : Génération des Rapports")
    from llm.report_generator import generate_full_report
    report = generate_full_report()

    # ── Étape 3 : Démonstration Chatbot ───────────────────────
    print("\n>>> ÉTAPE 3 : Démonstration Chatbot BI")
    from llm.chatbot import run_chatbot, get_client, get_dataset_context, chat
    import pandas as pd

    client  = get_client()
    df      = pd.read_csv("data/products_scored.csv", encoding="utf-8-sig")
    context = get_dataset_context(df)

    # Questions de démonstration automatique
    demo_questions = [
        "Quels sont les produits les mieux notés ?",
        "Quelle boutique a le meilleur rapport qualité/prix ?",
        "Donne-moi 2 recommandations marketing pour booster les ventes.",
    ]

    print("\n[Chatbot] Démonstration automatique :")
    history = []
    for q in demo_questions:
        print(f"\n  👤 {q}")
        response = chat(client, context, history, q)
        print(f"  🤖 {response}")
        history.append({"role": "user",      "content": q})
        history.append({"role": "assistant",  "content": response})

    # ── Rapport Final ─────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  RAPPORT FINAL — MODULE LLM")
    print("=" * 60)
    print(f"  ✅ Enrichissement : {len(df_enriched)} produits enrichis")
    print(f"  ✅ Rapport tendances généré")
    print(f"  ✅ Analyse concurrentielle générée")
    print(f"  ✅ Chatbot BI opérationnel")
    print(f"\n  Fichiers générés :")
    print(f"    data/top_k_enriched.csv")
    print(f"    data/llm_report.json")
    print("=" * 60)


if __name__ == "__main__":
    run_llm_pipeline()
