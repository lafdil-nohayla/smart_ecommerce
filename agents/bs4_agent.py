"""
agents/bs4_agent.py
-------------------
BS4Agent : scraping HTML statique avec requests + BeautifulSoup.
Cible : books.toscrape.com (site de démo gratuit et légal pour le scraping)
Extrait : titre, prix, note, disponibilité sur plusieurs pages.
"""

import requests
from bs4 import BeautifulSoup
import time
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.agent_base import BaseAgent, MessageBus, AgentStatus
from config import HEADERS, DELAY, TIMEOUT


# Site cible : démo légale pour scraping HTML statique
BS4_SITES = [
    {
        "name": "Books To Scrape",
        "base_url": "https://books.toscrape.com/catalogue/",
        "start_url": "https://books.toscrape.com/catalogue/page-1.html",
        "pays": "UK",
        "plateforme": "HTML/BeautifulSoup",
        "max_pages": 10
    }
]

# Correspondance notes texte → numérique
RATING_MAP = {
    "One": 1.0, "Two": 2.0, "Three": 3.0,
    "Four": 4.0, "Five": 5.0
}


class BS4Agent(BaseAgent):
    """
    Agent de scraping HTML statique.
    Utilise requests pour télécharger le HTML
    et BeautifulSoup pour parser et extraire les données produits.
    """

    def __init__(self, bus: MessageBus):
        super().__init__("BS4Agent", bus)

    def run(self):
        """
        Scrape les sites HTML statiques
        et envoie les résultats au DataAgent.
        """
        self.set_status(AgentStatus.WAITING)
        messages = self.receive_all()
        all_products = []

        sites = BS4_SITES
        for msg in messages:
            if msg.msg_type == "BS4_TASK":
                sites = msg.payload

        self.set_status(AgentStatus.RUNNING)

        for site in sites:
            products = self._scrape_site(site)
            all_products.extend(products)

        self.logger.info(f"BS4Agent total : {len(all_products)} produits extraits")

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

    def _scrape_site(self, site: dict) -> list:
        """Crawle et scrape toutes les pages d'un site HTML statique."""
        products = []
        current_url = site["start_url"]
        page = 1
        max_pages = site.get("max_pages", 10)

        self.logger.info(f"BS4 Scraping : {site['name']} ...")

        while current_url and page <= max_pages:
            try:
                response = requests.get(current_url, headers=HEADERS, timeout=TIMEOUT)
                if response.status_code != 200:
                    self.logger.warning(f"HTTP {response.status_code} sur page {page}")
                    break

                soup = BeautifulSoup(response.text, "lxml")
                page_products = self._extract_page(soup, site)
                products.extend(page_products)
                self.logger.info(f"  Page {page} : {len(page_products)} produits extraits")

                # Trouver le lien vers la page suivante
                next_btn = soup.select_one("li.next a")
                if next_btn:
                    next_href = next_btn.get("href", "")
                    current_url = site["base_url"] + next_href
                else:
                    self.logger.info(f"  Dernière page atteinte ({page})")
                    break

                page += 1
                time.sleep(DELAY)

            except Exception as e:
                self.logger.error(f"Erreur page {page} : {e}")
                break

        self.logger.info(f"  → {site['name']} : {len(products)} produits")
        return products

    def _extract_page(self, soup: BeautifulSoup, site: dict) -> list:
        """Extrait tous les produits d'une page HTML avec BeautifulSoup."""
        products = []
        articles = soup.select("article.product_pod")

        for article in articles:
            try:
                # Titre
                nom = article.select_one("h3 a")
                nom = nom["title"] if nom else ""

                # Prix : nettoyer "Â£51.77" → 51.77
                prix_tag = article.select_one("p.price_color")
                prix_str = prix_tag.text.strip() if prix_tag else "0"
                prix_str = prix_str.replace("Â£", "").replace("£", "").strip()
                try:
                    prix = float(prix_str)
                except:
                    prix = None

                # Note (classe CSS : "star-rating Three")
                rating_tag = article.select_one("p.star-rating")
                rating = None
                if rating_tag:
                    for cls in rating_tag.get("class", []):
                        if cls in RATING_MAP:
                            rating = RATING_MAP[cls]
                            break

                # Disponibilité
                avail_tag = article.select_one("p.availability")
                disponible = False
                if avail_tag:
                    disponible = "in stock" in avail_tag.text.lower()

                # URL produit
                url_tag = article.select_one("h3 a")
                url = ""
                if url_tag:
                    url = site["base_url"] + url_tag.get("href", "")

                products.append({
                    "nom":         nom,
                    "categorie":   "Books",
                    "marque":      "",
                    "prix":        prix,
                    "prix_promo":  None,
                    "remise":      None,
                    "devise":      "GBP",
                    "rating":      rating,
                    "nb_reviews":  None,
                    "stock":       None,
                    "disponible":  disponible,
                    "description": "",
                    "tags":        "",
                    "shop":        site["name"],
                    "pays":        site["pays"],
                    "plateforme":  site["plateforme"],
                    "url_produit": url,
                })

            except Exception as e:
                self.logger.warning(f"Extraction produit échouée : {e}")
                continue

        return products


if __name__ == "__main__":
    from core.agent_base import MessageBus
    bus = MessageBus()
    agent = BS4Agent(bus)
    agent.run()
    print("BS4Agent terminé.")
