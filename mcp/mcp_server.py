"""
mcp/mcp_server.py
-----------------
Serveur MCP Smart eCommerce avec outils spécialisés.
Expose des outils pour analyser les produits, clusters et règles.
"""

import os
import json
import pandas as pd
from mcp.mcp_architecture import MCPHost, MCPServer, MCPClient, MCPTool


# ══════════════════════════════════════════════════════════════
# OUTILS MCP SMART ECOMMERCE
# ══════════════════════════════════════════════════════════════

def tool_get_top_products(params: dict) -> dict:
    """Retourne les Top-K produits."""
    k    = params.get("k", 10)
    path = "data/top_k_products.csv"
    if not os.path.exists(path):
        return {"error": "Dataset Top-K non disponible"}
    df   = pd.read_csv(path, encoding="utf-8-sig")
    top  = df.head(k)[["rank","nom","categorie","prix","score","shop"]].to_dict("records")
    return {"top_products": top, "count": len(top)}


def tool_get_dataset_stats(params: dict) -> dict:
    """Retourne les statistiques du dataset."""
    path = "data/products_raw.csv"
    if not os.path.exists(path):
        return {"error": "Dataset non disponible"}
    df = pd.read_csv(path, encoding="utf-8-sig")
    return {
        "total_produits":  len(df),
        "boutiques":       df["shop"].nunique(),
        "categories":      df["categorie"].nunique(),
        "prix_moyen":      round(float(df["prix"].mean()), 2),
        "plateformes":     df["plateforme"].value_counts().to_dict(),
        "avec_promo":      int(df["prix_promo"].notna().sum()),
    }


def tool_get_cluster_info(params: dict) -> dict:
    """Retourne les informations sur les clusters."""
    path = "data/clustering_results.json"
    if not os.path.exists(path):
        return {"error": "Résultats clustering non disponibles"}
    with open(path) as f:
        return json.load(f)


def tool_get_association_rules(params: dict) -> dict:
    """Retourne les règles d'association."""
    n    = params.get("n", 5)
    path = "data/association_rules_shop.csv"
    if not os.path.exists(path):
        return {"error": "Règles non disponibles"}
    df    = pd.read_csv(path)
    rules = df.nlargest(n, "lift")[["antecedents","consequents","support","confidence","lift"]].to_dict("records")
    return {"rules": rules, "count": len(rules)}


def tool_search_products(params: dict) -> dict:
    """Recherche des produits par catégorie ou boutique."""
    path     = "data/products_scored.csv"
    categorie = params.get("categorie", "")
    boutique  = params.get("boutique", "")
    if not os.path.exists(path):
        return {"error": "Dataset non disponible"}
    df = pd.read_csv(path, encoding="utf-8-sig")
    if categorie:
        df = df[df["categorie"].str.contains(categorie, case=False, na=False)]
    if boutique:
        df = df[df["shop"].str.contains(boutique, case=False, na=False)]
    result = df.head(10)[["nom","categorie","prix","score","shop"]].to_dict("records")
    return {"products": result, "count": len(result)}


# ══════════════════════════════════════════════════════════════
# CRÉATION DU SYSTÈME MCP
# ══════════════════════════════════════════════════════════════

def create_mcp_system() -> tuple:
    """
    Crée et configure le système MCP complet :
    Host → Client → Server (avec outils eCommerce)
    """
    # 1. Host
    host = MCPHost("SmartEcommerce-Host")

    # 2. Serveur principal avec outils eCommerce
    server = MCPServer("ecommerce-server")

    server.register_tool(MCPTool(
        name        = "get_top_products",
        description = "Retourne les meilleurs produits selon le score ML",
        input_schema= {"type": "object", "properties": {"k": {"type": "integer", "description": "Nombre de produits"}}},
        handler     = tool_get_top_products
    ))

    server.register_tool(MCPTool(
        name        = "get_dataset_stats",
        description = "Retourne les statistiques globales du dataset",
        input_schema= {"type": "object", "properties": {}},
        handler     = tool_get_dataset_stats
    ))

    server.register_tool(MCPTool(
        name        = "get_cluster_info",
        description = "Retourne les informations sur les clusters KMeans/DBSCAN",
        input_schema= {"type": "object", "properties": {}},
        handler     = tool_get_cluster_info
    ))

    server.register_tool(MCPTool(
        name        = "get_association_rules",
        description = "Retourne les meilleures règles d'association",
        input_schema= {"type": "object", "properties": {"n": {"type": "integer"}}},
        handler     = tool_get_association_rules
    ))

    server.register_tool(MCPTool(
        name        = "search_products",
        description = "Recherche des produits par catégorie ou boutique",
        input_schema= {
            "type": "object",
            "properties": {
                "categorie": {"type": "string"},
                "boutique":  {"type": "string"}
            }
        },
        handler     = tool_search_products
    ))

    # 3. Enregistrer le serveur sur le host
    host.register_server(server)

    # 4. Créer un client
    client = host.create_client("dashboard-client", "ecommerce-server")

    return host, server, client


# ══════════════════════════════════════════════════════════════
# DÉMONSTRATION
# ══════════════════════════════════════════════════════════════

def run_mcp_demo():
    """Démonstration complète du système MCP."""
    print("\n" + "="*60)
    print("  Smart eCommerce — Architecture MCP")
    print("="*60)

    host, server, client = create_mcp_system()
    host.print_status()

    # Test ping
    print("1. Test connexion (ping)...")
    ok = client.ping()
    print(f"   → Serveur accessible : {ok}")

    # Liste des outils
    print("\n2. Liste des outils disponibles...")
    tools = client.list_tools()
    for t in tools:
        print(f"   • {t['name']} — {t['description']}")

    # Appel des outils
    print("\n3. Appel des outils...")

    print("\n   [get_dataset_stats]")
    stats = client.call_tool("get_dataset_stats")
    if not stats.get("isError"):
        s = stats["content"]
        print(f"   → Total : {s.get('total_produits')} produits")
        print(f"   → Prix moyen : ${s.get('prix_moyen')}")

    print("\n   [get_top_products] (top 5)")
    top = client.call_tool("get_top_products", {"k": 5})
    if not top.get("isError"):
        for p in top["content"].get("top_products", []):
            print(f"   → #{p['rank']} {p['nom']} — Score: {p['score']}")

    print("\n   [search_products] (catégorie: Books)")
    search = client.call_tool("search_products", {"categorie": "Books"})
    if not search.get("isError"):
        print(f"   → {search['content'].get('count')} produits trouvés")

    # Afficher les logs
    print("\n4. Journalisation des requêtes MCP...")
    all_logs = host.get_all_logs()
    for server_name, logs in all_logs.items():
        print(f"\n   Serveur : {server_name}")
        for log in logs:
            print(f"   [{log['timestamp']}] {log['type']:10} → {log['method']}")

    print("\n" + "="*60)
    print("  Architecture MCP validée !")
    print("="*60)

    # Sauvegarder les logs
    import os
    os.makedirs("data", exist_ok=True)
    with open("data/mcp_logs.json", "w", encoding="utf-8") as f:
        json.dump(host.get_all_logs(), f, indent=2, ensure_ascii=False)
    print("\n  Logs sauvegardés : data/mcp_logs.json")


if __name__ == "__main__":
    run_mcp_demo()
