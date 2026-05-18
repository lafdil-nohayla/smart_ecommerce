"""
agents/scraper_agent.py
-----------------------
ScraperAgent : extraction structurée des données produits.
Responsabilité : recevoir les pages brutes du CrawlerAgent,
extraire les champs utiles, et envoyer les données au DataAgent.
"""

import re
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.agent_base import BaseAgent, MessageBus, AgentStatus


class ScraperAgent(BaseAgent):
    """
    Agent de scraping : reçoit les pages brutes crawlées,
    extrait et structure les données produits,
    puis les transmet au DataAgent via A2A.
    """

    def __init__(self, bus: MessageBus):
        super().__init__("ScraperAgent", bus)

    def run(self):
        """
        Écoute les résultats de crawling (CRAWL_RESULT),
        extrait les données de chaque produit,
        et envoie les données structurées au DataAgent.
        """
        self.set_status(AgentStatus.WAITING)
        self.logger.info("En attente des données de crawling...")

        messages = self.receive_all()
        all_products = []

        for msg in messages:
            if msg.msg_type == "CRAWL_RESULT":
                self.set_status(AgentStatus.RUNNING)
                crawl_results = msg.payload  # liste de {site, pages}

                for result in crawl_results:
                    site  = result["site"]
                    pages = result["pages"]
                    plateforme = site.get("plateforme", "shopify")

                    self.logger.info(f"Scraping {site['name']} ({len(pages)} pages)...")

                    for page_data in pages:
                        items = page_data.get("items", [])
                        for item in items:
                            product = self._extract(item, site, plateforme)
                            if product:
                                all_products.append(product)

                    self.logger.info(f"  → {site['name']} : extraction terminée")

        self.logger.info(f"Total extrait : {len(all_products)} produits")

        # Envoie les données structurées au DataAgent
        self.send(
            receiver="DataAgent",
            msg_type="SCRAPED_DATA",
            payload=all_products
        )

        self.set_status(AgentStatus.DONE)
        self.send(
            receiver="OrchestratorAgent",
            msg_type="STATUS",
            payload={"agent": self.name, "status": "done", "products": len(all_products)}
        )

    def _extract(self, item: dict, site: dict, plateforme: str) -> dict:
        """Dispatch vers la méthode d'extraction selon la plateforme."""
        try:
            if plateforme == "shopify":
                return self._extract_shopify(item, site)
            elif plateforme == "woocommerce":
                return self._extract_woocommerce(item, site)
        except Exception as e:
            self.logger.warning(f"Extraction échouée : {e}")
        return None

    # ----------------------------------------------------------
    # Extraction Shopify
    # ----------------------------------------------------------
    def _extract_shopify(self, p: dict, site: dict) -> dict:
        variants = p.get("variants", [])
        prix, prix_promo, stock_total, disponible = None, None, 0, False

        if variants:
            prices, compare_prices = [], []
            for v in variants:
                try:    prices.append(float(v.get("price") or 0))
                except: pass
                try:
                    cp = v.get("compare_at_price")
                    if cp: compare_prices.append(float(cp))
                except: pass
                try:    stock_total += int(v.get("inventory_quantity") or 0)
                except: pass
                if v.get("available"): disponible = True

            prix = min(prices) if prices else None
            prix_promo = min(compare_prices) if compare_prices else None
            if prix and prix_promo and prix_promo < prix:
                prix, prix_promo = prix_promo, prix

        tags = ", ".join(p.get("tags", [])) if p.get("tags") else ""
        description = self._strip_html(p.get("body_html", ""))

        return {
            "nom":         p.get("title", ""),
            "categorie":   p.get("product_type") or p.get("vendor") or "Uncategorized",
            "marque":      p.get("vendor", ""),
            "prix":        prix,
            "prix_promo":  prix_promo,
            "remise":      None,
            "devise":      "USD",
            "rating":      None,
            "nb_reviews":  None,
            "stock":       stock_total,
            "disponible":  disponible,
            "description": description,
            "tags":        tags,
            "shop":        site["name"],
            "pays":        site["pays"],
            "plateforme":  "Shopify",
            "url_produit": f"{site['url']}/products/{p.get('handle', '')}",
        }

    # ----------------------------------------------------------
    # Extraction WooCommerce
    # ----------------------------------------------------------
    def _extract_woocommerce(self, p: dict, site: dict) -> dict:
        prix, prix_promo = None, None
        try:    prix = float(p.get("regular_price") or p.get("price") or 0) or None
        except: pass
        try:
            sale = p.get("sale_price")
            if sale: prix_promo = float(sale)
        except: pass

        cats     = p.get("categories", [])
        categorie = cats[0]["name"] if cats else "Uncategorized"
        tags_list = p.get("tags", [])
        tags      = ", ".join([t["name"] for t in tags_list])

        marque = ""
        for attr in p.get("attributes", []):
            if attr.get("name", "").lower() in ["brand", "marque"]:
                opts = attr.get("options", [])
                marque = opts[0] if opts else ""
                break

        rating, nb_reviews = None, None
        try:
            r = p.get("average_rating")
            if r: rating = float(r)
            nb_reviews = p.get("rating_count") or p.get("review_count")
        except: pass

        description = self._strip_html(
            p.get("short_description") or p.get("description", "")
        )

        stock     = p.get("stock_quantity")
        disponible = p.get("in_stock", False) or p.get("stock_status") == "instock"

        return {
            "nom":         p.get("name", ""),
            "categorie":   categorie,
            "marque":      marque,
            "prix":        prix,
            "prix_promo":  prix_promo,
            "remise":      None,
            "devise":      "USD",
            "rating":      rating,
            "nb_reviews":  nb_reviews,
            "stock":       stock,
            "disponible":  disponible,
            "description": description,
            "tags":        tags,
            "shop":        site["name"],
            "pays":        site["pays"],
            "plateforme":  "WooCommerce",
            "url_produit": p.get("permalink", ""),
        }

    def _strip_html(self, text: str) -> str:
        """Supprime les balises HTML d'un texte."""
        if not text:
            return ""
        text = re.sub(r"<[^>]+>", " ", str(text))
        return re.sub(r"\s+", " ", text).strip()
