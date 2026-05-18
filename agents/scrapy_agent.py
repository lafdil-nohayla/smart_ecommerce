"""
agents/scrapy_agent.py
----------------------
ScrapyAgent : lance le spider Scrapy et récupère les résultats.
Scrapy est un framework complet de scraping qui gère :
- la file d'attente des requêtes
- le retry automatique
- le respect de robots.txt
- les pipelines de données
"""

import json
import os
import subprocess
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.agent_base import BaseAgent, MessageBus, AgentStatus


class ScrapyAgent(BaseAgent):
    """
    Agent Scrapy : lance le spider BooksSpider via subprocess,
    lit le fichier JSON généré, et envoie les données au DataAgent.
    """

    def __init__(self, bus: MessageBus):
        super().__init__("ScrapyAgent", bus)
        self.output_file = "data/scrapy_products.json"

    def run(self) -> list:
        self.set_status(AgentStatus.RUNNING)
        self.logger.info("Lancement du spider Scrapy...")

        # S'assurer que le dossier data existe
        os.makedirs("data", exist_ok=True)

        # Supprimer l'ancien fichier si existe (évite le bug --overwrite)
        if os.path.exists(self.output_file):
            os.remove(self.output_file)

        # Lancer le spider Scrapy via subprocess
        spider_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "scrapy_spider", "books_spider.py"
        )

        try:
            result = subprocess.run(
                ["scrapy", "runspider", spider_path,
                 "-o", self.output_file,
                 "-s", "LOG_LEVEL=WARNING"],
                capture_output=True, text=True, timeout=120
            )
            if result.returncode != 0:
                self.logger.error(f"Scrapy error: {result.stderr[:200]}")
        except subprocess.TimeoutExpired:
            self.logger.error("Scrapy timeout après 120s")
        except Exception as e:
            self.logger.error(f"Erreur lancement Scrapy : {e}")

        # Lire les résultats JSON
        products = []
        if os.path.exists(self.output_file):
            try:
                with open(self.output_file, "r", encoding="utf-8") as f:
                    products = json.load(f)
                self.logger.info(f"Scrapy : {len(products)} produits récupérés")
            except Exception as e:
                self.logger.error(f"Erreur lecture JSON Scrapy : {e}")
        else:
            self.logger.warning("Fichier Scrapy JSON introuvable")

        # Envoyer via bus A2A
        self.send(receiver="DataAgent", msg_type="SCRAPED_DATA", payload=products)
        self.set_status(AgentStatus.DONE)
        self.send(receiver="OrchestratorAgent", msg_type="STATUS",
                  payload={"agent": self.name, "status": "done", "products": len(products)})
        return products


if __name__ == "__main__":
    from core.agent_base import MessageBus
    bus = MessageBus()
    agent = ScrapyAgent(bus)
    products = agent.run()
    print(f"\nApercu ({len(products)} produits Scrapy) :")
    for p in products[:5]:
        print(f"  {str(p.get('nom',''))[:40]:<40} | GBP{p.get('prix')} | rating:{p.get('rating')}")