"""
agents/crawler_agent.py
-----------------------
CrawlerAgent : navigation systématique sur plusieurs pages d'un site.
Responsabilité : découvrir et retourner toutes les URLs de produits
ou les pages JSON à scraper. Envoie les URLs au ScraperAgent via le bus A2A.
"""

import requests
import time
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.agent_base import BaseAgent, MessageBus, AgentStatus
from config import HEADERS, DELAY, TIMEOUT, PRODUCTS_PER_PAGE, MAX_PAGES


class CrawlerAgent(BaseAgent):
    """
    Agent de crawling : navigue page par page sur un site
    et découvre toutes les URLs/pages contenant des produits.
    Communique les pages trouvées au ScraperAgent via A2A.
    """

    def __init__(self, bus: MessageBus):
        super().__init__("CrawlerAgent", bus)

    def run(self):
        """
        Écoute les tâches CRAWL_TASK envoyées par l'OrchestratorAgent.
        Pour chaque site reçu, crawle toutes ses pages et envoie
        les résultats au ScraperAgent.
        """
        self.set_status(AgentStatus.WAITING)
        self.logger.info("En attente de tâches de crawling...")

        messages = self.receive_all()
        results = []

        for msg in messages:
            if msg.msg_type == "CRAWL_TASK":
                site = msg.payload
                self.set_status(AgentStatus.RUNNING)
                pages = self._crawl_site(site)
                results.append({
                    "site": site,
                    "pages": pages
                })

        # Envoie tous les résultats au ScraperAgent
        self.send(
            receiver="ScraperAgent",
            msg_type="CRAWL_RESULT",
            payload=results
        )

        self.set_status(AgentStatus.DONE)
        # Notifie l'orchestrateur que le crawling est terminé
        self.send(
            receiver="OrchestratorAgent",
            msg_type="STATUS",
            payload={"agent": self.name, "status": "done", "sites_crawled": len(results)}
        )

    def _crawl_site(self, site: dict) -> list:
        """
        Navigue page par page sur un site et retourne
        la liste des pages avec leurs données JSON brutes.
        """
        plateforme = site.get("plateforme", "shopify")
        pages_data = []
        page = 1

        self.logger.info(f"Crawling [{plateforme}] {site['name']} ...")

        while page <= MAX_PAGES:
            url = self._build_url(site, page)
            if not url:
                break

            try:
                response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)

                if response.status_code == 403:
                    self.logger.warning(f"Accès bloqué (403) sur {site['name']}")
                    break
                if response.status_code == 404:
                    self.logger.warning(f"Page introuvable (404) sur {site['name']}")
                    break
                if response.status_code != 200:
                    self.logger.warning(f"HTTP {response.status_code} sur page {page}")
                    break

                data = response.json()

                # Shopify : liste dans "products"
                if plateforme == "shopify":
                    items = data.get("products", [])
                # WooCommerce : liste directe
                elif plateforme == "woocommerce":
                    items = data if isinstance(data, list) else []
                else:
                    items = []

                if not items:
                    self.logger.info(f"Page {page} vide → crawling terminé pour {site['name']}")
                    break

                pages_data.append({
                    "page": page,
                    "url": url,
                    "items": items,
                    "plateforme": plateforme
                })

                self.logger.info(f"  Page {page} crawlée : {len(items)} éléments trouvés")

                # WooCommerce : vérifier le nombre total de pages
                if plateforme == "woocommerce":
                    total_pages = int(response.headers.get("X-WP-TotalPages", 1))
                    if page >= total_pages:
                        break

                page += 1
                time.sleep(DELAY)

            except requests.exceptions.Timeout:
                self.logger.error(f"Timeout sur page {page} de {site['name']}")
                break
            except Exception as e:
                self.logger.error(f"Erreur crawling page {page} : {e}")
                break

        self.logger.info(f"  → {len(pages_data)} pages crawlées pour {site['name']}")
        return pages_data

    def _build_url(self, site: dict, page: int) -> str:
        """Construit l'URL de la page selon la plateforme."""
        plateforme = site.get("plateforme", "shopify")
        base_url = site.get("api_url", "")

        if plateforme == "shopify":
            return f"{base_url}?limit={PRODUCTS_PER_PAGE}&page={page}"
        elif plateforme == "woocommerce":
            auth = ""
            if site.get("consumer_key"):
                auth = f"consumer_key={site['consumer_key']}&consumer_secret={site['consumer_secret']}&"
            return f"{base_url}?{auth}per_page=100&page={page}&status=publish"
        return ""
