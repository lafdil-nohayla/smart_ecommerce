"""
agents/orchestrator_agent.py
-----------------------------
OrchestratorAgent : chef d'orchestre du système A2A complet.
Pilote 6 agents : Crawler, Scraper, BS4, Playwright, Scrapy, Data.
"""

import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime
from core.agent_base import BaseAgent, MessageBus, AgentStatus
from agents.crawler_agent import CrawlerAgent
from agents.scraper_agent import ScraperAgent
from agents.data_agent import DataAgent
from agents.bs4_agent import BS4Agent
from agents.playwright_agent import PlaywrightAgent
from agents.scrapy_agent import ScrapyAgent
from config import SHOPIFY_SITES, WOOCOMMERCE_SITES


class OrchestratorAgent(BaseAgent):
    """
    Orchestre le pipeline A2A complet avec 6 agents :

    Flux :
      Orchestrator → CrawlerAgent   (API Shopify/WooCommerce)
      Orchestrator → BS4Agent       (scraping HTML statique)
      Orchestrator → PlaywrightAgent (scraping JS dynamique)
      Orchestrator → ScrapyAgent    (spider Scrapy structuré)
      Tous         → DataAgent      (nettoyage + CSV)
      DataAgent    → Orchestrator   (rapport final)
    """

    def __init__(self, bus: MessageBus):
        super().__init__("OrchestratorAgent", bus)
        self.crawler        = CrawlerAgent(bus)
        self.scraper        = ScraperAgent(bus)
        self.bs4_agent      = BS4Agent(bus)
        self.playwright_agent = PlaywrightAgent(bus)
        self.scrapy_agent   = ScrapyAgent(bus)
        self.data_agent     = DataAgent(bus)

    def run(self):
        self._print_banner()
        self.set_status(AgentStatus.RUNNING)

        # ── Étape 1 : API Shopify/WooCommerce (Crawler + Scraper) ────
        self.logger.info("Étape 1 — API Shopify/WooCommerce (Crawler → Scraper)")
        all_sites = self._prepare_sites()
        for site in all_sites:
            self.send(receiver="CrawlerAgent", msg_type="CRAWL_TASK", payload=site)
        self.crawler.run()
        self.scraper.run()

        # ── Étape 2 : BeautifulSoup (scraping HTML statique) ─────────
        self.logger.info("Étape 2 — BeautifulSoup (scraping HTML statique)")
        self.bs4_agent.run()

        # ── Étape 3 : Playwright (scraping JS dynamique) ─────────────
        self.logger.info("Étape 3 — Playwright (scraping JS dynamique)")
        self.playwright_agent.run()

        # ── Étape 4 : Scrapy (spider structuré) ──────────────────────
        self.logger.info("Étape 4 — Scrapy (spider structuré)")
        self.scrapy_agent.run()

        # ── Étape 5 : DataAgent consolide tout ───────────────────────
        self.logger.info("Étape 5 — DataAgent : consolidation et sauvegarde")
        self.data_agent.run()

        # ── Étape 6 : Rapport final ───────────────────────────────────
        self.logger.info("Étape 6 — Rapport final")
        self._collect_statuses()
        self.set_status(AgentStatus.DONE)

    def _prepare_sites(self) -> list:
        sites = []
        for s in SHOPIFY_SITES:
            s["plateforme"] = "shopify"
            sites.append(s)
        for s in WOOCOMMERCE_SITES:
            s["plateforme"] = "woocommerce"
            sites.append(s)
        return sites

    def _collect_statuses(self):
        messages = self.receive_all()
        print("\n" + "=" * 60)
        print("  RAPPORT DU PIPELINE A2A COMPLET")
        print("=" * 60)

        for msg in messages:
            if msg.msg_type == "STATUS":
                p = msg.payload or {}
                print(f"\n  Agent  : {p.get('agent', msg.sender)}")
                print(f"  Statut : {p.get('status','?').upper()}")
                if "products" in p:
                    print(f"  Produits : {p['products']}")
                if "sites_crawled" in p:
                    print(f"  Sites crawlés : {p['sites_crawled']}")
                if "stats" in p:
                    s = p["stats"]
                    print(f"  ── Statistiques dataset ──")
                    print(f"     Total produits  : {s.get('total_produits')}")
                    print(f"     Plateformes     : {s.get('plateformes')}")
                    print(f"     Boutiques       : {s.get('boutiques')}")
                    print(f"     Catégories      : {s.get('categories')}")
                    print(f"     Prix moyen      : {s.get('prix_moyen')} USD")
                    print(f"     Avec rating     : {s.get('avec_rating')}")
                    print(f"     Avec promotion  : {s.get('avec_promo')}")
                    print(f"     Disponibles     : {s.get('disponibles')}")
                if "csv" in p:
                    print(f"  Fichier CSV : {p['csv']}")

        print("\n" + "=" * 60)
        self.bus.print_history()

    def _print_banner(self):
        print("\n" + "=" * 60)
        print("  Smart eCommerce — Système Multi-Agents A2A Complet")
        print(f"  Démarré le : {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        print("=" * 60)
        print("  Agents enregistrés :")
        print("    - OrchestratorAgent   (coordination)")
        print("    - CrawlerAgent        (API Shopify/WooCommerce)")
        print("    - ScraperAgent        (extraction structurée)")
        print("    - BS4Agent            (scraping HTML statique)")
        print("    - PlaywrightAgent     (scraping JS dynamique)")
        print("    - ScrapyAgent         (spider Scrapy structuré)")
        print("    - DataAgent           (nettoyage + sauvegarde CSV)")
        print("=" * 60)
