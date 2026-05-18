"""
llm/chatbot.py
--------------
Chatbot BI conversationnel pour interroger le dataset eCommerce.
"""

import os
import pandas as pd
from groq import Groq

MODEL = "llama-3.1-8b-instant"


def get_client():
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY non définie !")
    return Groq(api_key=api_key)


def get_dataset_context(df: pd.DataFrame) -> str:
    """Génère un contexte résumé du dataset pour le LLM."""
    stats = {
        "total":        len(df),
        "boutiques":    df["shop"].nunique() if "shop" in df.columns else 0,
        "categories":   df["categorie"].nunique() if "categorie" in df.columns else 0,
        "prix_moyen":   round(df["prix"].mean(), 2) if "prix" in df.columns else 0,
        "top_cat":      df["categorie"].value_counts().head(3).to_dict() if "categorie" in df.columns else {},
        "top_shop":     df["shop"].value_counts().head(3).to_dict() if "shop" in df.columns else {},
        "avec_promo":   int(df["prix_promo"].notna().sum()) if "prix_promo" in df.columns else 0,
        "disponibles":  int(df["disponible"].sum()) if "disponible" in df.columns else 0,
    }

    context = f"""Tu es un assistant BI spécialisé en analyse e-commerce. 
Tu as accès à un dataset de {stats['total']} produits e-commerce avec les informations suivantes :
- Boutiques : {stats['boutiques']} boutiques ({stats['top_shop']})
- Catégories : {stats['categories']} catégories (top: {stats['top_cat']})
- Prix moyen : ${stats['prix_moyen']}
- Produits avec promotion : {stats['avec_promo']}
- Produits disponibles : {stats['disponibles']}

Réponds en français de façon concise et précise aux questions sur ces données e-commerce.
Si la question nécessite des données spécifiques que tu n'as pas, dis-le clairement."""

    return context


def chat(client: Groq, context: str, history: list, user_message: str) -> str:
    """Envoie un message au chatbot et retourne la réponse."""
    messages = [{"role": "system", "content": context}]
    messages.extend(history)
    messages.append({"role": "user", "content": user_message})

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            max_tokens=300,
            temperature=0.7
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Erreur : {e}"


def run_chatbot(df_path: str = "data/products_scored.csv"):
    """Lance le chatbot en mode terminal."""
    print(f"\n{'='*60}")
    print("  CHATBOT BI — Smart eCommerce")
    print("  Posez vos questions sur le dataset !")
    print("  Tapez 'quit' pour quitter")
    print(f"{'='*60}\n")

    client  = get_client()
    df      = pd.read_csv(df_path, encoding="utf-8-sig")
    context = get_dataset_context(df)
    history = []

    # Questions de démonstration
    demo_questions = [
        "Combien de produits sont disponibles en stock ?",
        "Quelles sont les catégories les plus représentées ?",
        "Quel est le prix moyen des produits ?",
        "Quelles boutiques proposent le plus de promotions ?",
        "Donne-moi une recommandation pour augmenter les ventes.",
    ]

    print("[Chatbot] Mode démonstration — Questions prédéfinies :\n")

    for question in demo_questions:
        print(f"👤 Question : {question}")
        response = chat(client, context, history, question)
        print(f"🤖 Réponse  : {response}\n")
        print("-" * 50)

        # Ajouter à l'historique
        history.append({"role": "user",      "content": question})
        history.append({"role": "assistant",  "content": response})

        # Limiter l'historique à 10 messages
        if len(history) > 10:
            history = history[-10:]

    # Mode interactif
    print("\n[Chatbot] Mode interactif — Posez vos propres questions :\n")
    while True:
        user_input = input("👤 Vous : ").strip()
        if user_input.lower() in ["quit", "exit", "q"]:
            print("Au revoir !")
            break
        if not user_input:
            continue

        response = chat(client, context, history, user_input)
        print(f"🤖 Bot : {response}\n")

        history.append({"role": "user",     "content": user_input})
        history.append({"role": "assistant", "content": response})
        if len(history) > 10:
            history = history[-10:]


if __name__ == "__main__":
    run_chatbot()
