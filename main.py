"""
main.py
-------
Point d'entrée du système A2A Smart eCommerce.
Lance l'OrchestratorAgent qui pilote tout le pipeline.
"""

from core.agent_base import MessageBus
from agents.orchestrator_agent import OrchestratorAgent


def main():
    # Créer le bus de messages partagé entre tous les agents
    bus = MessageBus()

    # Créer et lancer l'orchestrateur
    orchestrator = OrchestratorAgent(bus)
    orchestrator.run()


if __name__ == "__main__":
    main()
