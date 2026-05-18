"""
core/agent_base.py
------------------
Système de base A2A (Agent-to-Agent) :
- Message     : unité de communication entre agents
- AgentStatus : états possibles d'un agent
- BaseAgent   : classe mère dont héritent tous les agents
- MessageBus  : bus de messages central (communication A2A)
"""

import uuid
import time
import logging
from datetime import datetime
from enum import Enum
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Callable

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s - %(message)s",
    datefmt="%H:%M:%S"
)


# ============================================================
# Énumération des états d'un agent
# ============================================================
class AgentStatus(Enum):
    IDLE      = "idle"       # En attente
    RUNNING   = "running"    # En cours d'exécution
    DONE      = "done"       # Terminé avec succès
    ERROR     = "error"      # Terminé en erreur
    WAITING   = "waiting"    # En attente d'un autre agent


# ============================================================
# Message A2A : unité de communication entre agents
# ============================================================
@dataclass
class Message:
    sender:    str                        # Nom de l'agent émetteur
    receiver:  str                        # Nom de l'agent destinataire
    msg_type:  str                        # Type : TASK, RESULT, STATUS, ERROR
    payload:   Any = None                 # Données transportées
    msg_id:    str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))

    def __str__(self):
        return (f"[{self.timestamp}] MSG#{self.msg_id} "
                f"{self.sender} → {self.receiver} "
                f"({self.msg_type})")


# ============================================================
# Bus de messages central : permet aux agents de communiquer
# ============================================================
class MessageBus:
    """
    Canal de communication partagé entre tous les agents.
    Chaque agent peut publier et s'abonner à des messages.
    """
    def __init__(self):
        self._queues: Dict[str, List[Message]] = {}
        self._history: List[Message] = []
        self.logger = logging.getLogger("MessageBus")

    def register(self, agent_name: str):
        """Enregistre un agent sur le bus."""
        if agent_name not in self._queues:
            self._queues[agent_name] = []
            self.logger.info(f"Agent enregistré : {agent_name}")

    def send(self, message: Message):
        """Envoie un message à un agent destinataire."""
        if message.receiver not in self._queues:
            self._queues[message.receiver] = []
        self._queues[message.receiver].append(message)
        self._history.append(message)
        self.logger.info(str(message))

    def receive(self, agent_name: str) -> Optional[Message]:
        """Récupère le prochain message dans la file d'un agent."""
        queue = self._queues.get(agent_name, [])
        return queue.pop(0) if queue else None

    def receive_all(self, agent_name: str) -> List[Message]:
        """Récupère tous les messages en attente pour un agent."""
        messages = self._queues.get(agent_name, []).copy()
        self._queues[agent_name] = []
        return messages

    def has_messages(self, agent_name: str) -> bool:
        return bool(self._queues.get(agent_name))

    def get_history(self) -> List[Message]:
        return self._history.copy()

    def print_history(self):
        print("\n" + "=" * 60)
        print("  HISTORIQUE DES COMMUNICATIONS A2A")
        print("=" * 60)
        for msg in self._history:
            payload_preview = ""
            if isinstance(msg.payload, list):
                payload_preview = f"[{len(msg.payload)} éléments]"
            elif isinstance(msg.payload, dict):
                payload_preview = str(msg.payload)[:60]
            elif msg.payload:
                payload_preview = str(msg.payload)[:60]
            print(f"  {msg}  |  payload: {payload_preview}")
        print("=" * 60)


# ============================================================
# Classe de base pour tous les agents
# ============================================================
class BaseAgent:
    """
    Classe mère dont héritent tous les agents du système A2A.
    Chaque agent a un nom, un statut, et communique via le MessageBus.
    """
    def __init__(self, name: str, bus: MessageBus):
        self.name   = name
        self.bus    = bus
        self.status = AgentStatus.IDLE
        self.logger = logging.getLogger(name)
        self.bus.register(name)

    def send(self, receiver: str, msg_type: str, payload: Any = None):
        """Envoie un message à un autre agent."""
        msg = Message(
            sender=self.name,
            receiver=receiver,
            msg_type=msg_type,
            payload=payload
        )
        self.bus.send(msg)

    def receive(self) -> Optional[Message]:
        """Reçoit le prochain message destiné à cet agent."""
        return self.bus.receive(self.name)

    def receive_all(self) -> List[Message]:
        """Reçoit tous les messages en attente."""
        return self.bus.receive_all(self.name)

    def set_status(self, status: AgentStatus):
        self.status = status
        self.logger.info(f"Statut → {status.value.upper()}")

    def run(self, *args, **kwargs):
        """Méthode principale à surcharger dans chaque agent."""
        raise NotImplementedError(f"{self.name} doit implémenter run()")

    def __repr__(self):
        return f"<Agent:{self.name} status={self.status.value}>"
