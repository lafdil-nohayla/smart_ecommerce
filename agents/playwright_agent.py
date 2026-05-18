"""
agents/playwright_agent.py
--------------------------
PlaywrightAgent : scraping de sites JavaScript dynamiques avec Playwright.
Cible : quotes.toscrape.com/scroll (page avec scroll infini JS)
Gère : rendu JavaScript, scroll automatique, attente du DOM.
"""

import sys, os, time
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.agent_base import BaseAgent, MessageBus, AgentStatus


PLAYWRIGHT_SITES = [
    {
        "name": "Quotes JS Dynamic",
        "url": "https://quotes.toscrape.com/scroll",
        "pays": "Demo",
        "plateforme": "JavaScript/Playwright",
        "max_scrolls": 8
    }
]


class PlaywrightAgent(BaseAgent):
    """
    Agent de scraping JavaScript dynamique.
    Pilote un vrai navigateur Chromium headless,
    gère le JavaScript et le scroll infini.
    """

    def __init__(self, bus: MessageBus):
        super().__init__("PlaywrightAgent", bus)

    def run(self):
        self.set_status(AgentStatus.WAITING)
        messages = self.receive_all()
        all_products = []

        sites = PLAYWRIGHT_SITES
        for msg in messages:
            if msg.msg_type == "PLAYWRIGHT_TASK":
                sites = msg.payload

        self.set_status(AgentStatus.RUNNING)

        for site in sites:
            products = self._scrape_dynamic(site)
            all_products.extend(products)

        self.logger.info(f"PlaywrightAgent total : {len(all_products)} items extraits")

        self.send(receiver="DataAgent", msg_type="SCRAPED_DATA", payload=all_products)
        self.set_status(AgentStatus.DONE)
        self.send(
            receiver="OrchestratorAgent",
            msg_type="STATUS",
            payload={"agent": self.name, "status": "done", "products": len(all_products)}
        )

    def _scrape_dynamic(self, site: dict) -> list:
        """Scrape un site JS dynamique avec scroll infini."""
        from playwright.sync_api import sync_playwright

        products = []
        self.logger.info(f"Playwright Scraping : {site['name']} ...")

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page(
                    user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
                )

                self.logger.info(f"  Navigation vers {site['url']}")
                page.goto(site["url"], wait_until="networkidle", timeout=30000)

                max_scrolls = site.get("max_scrolls", 5)
                for i in range(max_scrolls):
                    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    self.logger.info(f"  Scroll {i+1}/{max_scrolls} — chargement JS...")
                    time.sleep(1.5)

                quotes = page.query_selector_all(".quote")
                self.logger.info(f"  {len(quotes)} éléments trouvés après scrolling")

                for quote in quotes:
                    try:
                        text_el  = quote.query_selector(".text")
                        author_el = quote.query_selector(".author")
                        tag_els   = quote.query_selector_all(".tag")

                        text   = text_el.inner_text().strip().strip('"') if text_el else ""
                        author = author_el.inner_text().strip() if author_el else ""
                        tags   = ", ".join([t.inner_text() for t in tag_els])

                        products.append({
                            "nom":         text[:100],
                            "categorie":   "Quotes",
                            "marque":      author,
                            "prix":        None,
                            "prix_promo":  None,
                            "remise":      None,
                            "devise":      None,
                            "rating":      None,
                            "nb_reviews":  None,
                            "stock":       None,
                            "disponible":  True,
                            "description": text,
                            "tags":        tags,
                            "shop":        site["name"],
                            "pays":        site["pays"],
                            "plateforme":  site["plateforme"],
                            "url_produit": site["url"],
                        })
                    except Exception as e:
                        self.logger.warning(f"Extraction item : {e}")

                browser.close()
                self.logger.info(f"  → {site['name']} : {len(products)} items extraits")

        except Exception as e:
            self.logger.error(f"Playwright erreur : {e}")

        return products


if __name__ == "__main__":
    from core.agent_base import MessageBus
    bus = MessageBus()
    agent = PlaywrightAgent(bus)
    agent.run()
