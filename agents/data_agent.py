"""
agents/data_agent.py
--------------------
DataAgent : nettoyage, normalisation et sauvegarde du dataset final.
Responsabilité : recevoir les données brutes du ScraperAgent,
les nettoyer, les normaliser, et sauvegarder le CSV final.
"""

import os
import pandas as pd
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.agent_base import BaseAgent, MessageBus, AgentStatus
from utils.data_cleaner import normalize_dataframe
from config import OUTPUT_CSV


class DataAgent(BaseAgent):
    """
    Agent de données : reçoit les produits extraits,
    nettoie et normalise le dataset,
    sauvegarde le CSV final et notifie l'orchestrateur.
    """

    def __init__(self, bus: MessageBus):
        super().__init__("DataAgent", bus)
        self.df = None

    def run(self):
        """
        Écoute les données du ScraperAgent (SCRAPED_DATA),
        nettoie, normalise et sauvegarde le dataset.
        """
        self.set_status(AgentStatus.WAITING)
        self.logger.info("En attente des données du ScraperAgent...")

        messages = self.receive_all()
        all_products = []

        for msg in messages:
            if msg.msg_type == "SCRAPED_DATA":
                self.set_status(AgentStatus.RUNNING)
                products = msg.payload or []
                all_products.extend(products)
                self.logger.info(f"Reçu {len(products)} produits du ScraperAgent")

        if not all_products:
            self.logger.error("Aucun produit reçu !")
            self.set_status(AgentStatus.ERROR)
            self.send(
                receiver="OrchestratorAgent",
                msg_type="STATUS",
                payload={"agent": self.name, "status": "error", "msg": "Aucun produit"}
            )
            return

        # Nettoyage et normalisation
        self.logger.info(f"Nettoyage de {len(all_products)} produits...")
        df = pd.DataFrame(all_products)
        self.df = normalize_dataframe(df)

        # Sauvegarde CSV
        os.makedirs(os.path.dirname(OUTPUT_CSV), exist_ok=True)
        self.df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
        self.logger.info(f"Dataset sauvegardé : {OUTPUT_CSV} ({len(self.df)} produits)")

        # Rapport statistique
        stats = self._compute_stats()

        self.set_status(AgentStatus.DONE)
        self.send(
            receiver="OrchestratorAgent",
            msg_type="STATUS",
            payload={
                "agent":   self.name,
                "status":  "done",
                "stats":   stats,
                "csv":     OUTPUT_CSV
            }
        )

    def _compute_stats(self) -> dict:
        """Calcule les statistiques du dataset final."""
        df = self.df
        return {
            "total_produits":     len(df),
            "plateformes":        df["plateforme"].value_counts().to_dict(),
            "boutiques":          df["shop"].nunique(),
            "categories":         df["categorie"].nunique(),
            "prix_moyen":         round(df["prix"].mean(), 2) if df["prix"].notna().any() else None,
            "prix_min":           df["prix"].min(),
            "prix_max":           df["prix"].max(),
            "avec_rating":        int(df["rating"].notna().sum()),
            "avec_promo":         int(df["prix_promo"].notna().sum()),
            "disponibles":        int(df["disponible"].sum()) if "disponible" in df else 0,
        }
