"""
mcp/mcp_architecture.py
-----------------------
Architecture MCP (Model Context Protocol) — Anthropic
Implémente les 3 composants : Host, Client, Server

Référence : https://modelcontextprotocol.io/docs/concepts/architecture
"""

import json
import logging
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Callable
from enum import Enum

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s - %(message)s",
    datefmt="%H:%M:%S"
)


# ══════════════════════════════════════════════════════════════
# TYPES MCP
# ══════════════════════════════════════════════════════════════

class MCPMessageType(Enum):
    REQUEST     = "request"
    RESPONSE    = "response"
    NOTIFICATION= "notification"
    ERROR       = "error"


class MCPMessage:
    """Message MCP standard (JSON-RPC 2.0)."""
    def __init__(self, method: str, params: Any = None,
                 msg_id: str = None, msg_type: MCPMessageType = MCPMessageType.REQUEST):
        self.id        = msg_id or str(uuid.uuid4())[:8]
        self.method    = method
        self.params    = params
        self.type      = msg_type
        self.timestamp = datetime.now().strftime("%H:%M:%S")

    def to_dict(self) -> dict:
        return {
            "jsonrpc": "2.0",
            "id":      self.id,
            "method":  self.method,
            "params":  self.params,
            "type":    self.type.value,
            "timestamp": self.timestamp
        }

    def __str__(self):
        return f"[{self.timestamp}] MCP#{self.id} {self.type.value.upper()} → {self.method}"


class MCPTool:
    """Outil MCP exposé par un serveur."""
    def __init__(self, name: str, description: str,
                 input_schema: dict, handler: Callable):
        self.name         = name
        self.description  = description
        self.input_schema = input_schema
        self.handler      = handler

    def execute(self, params: dict) -> Any:
        return self.handler(params)


# ══════════════════════════════════════════════════════════════
# MCP SERVER
# ══════════════════════════════════════════════════════════════

class MCPServer:
    """
    MCP Server : expose des outils et ressources aux clients.
    Responsable de l'exécution des outils et du respect des permissions.
    """

    def __init__(self, name: str):
        self.name    = name
        self.tools:  Dict[str, MCPTool] = {}
        self.logs:   List[dict] = []
        self.logger  = logging.getLogger(f"MCPServer:{name}")
        self.logger.info(f"Serveur MCP démarré : {name}")

    def register_tool(self, tool: MCPTool):
        """Enregistre un outil sur le serveur."""
        self.tools[tool.name] = tool
        self.logger.info(f"Outil enregistré : {tool.name}")

    def handle_request(self, message: MCPMessage) -> MCPMessage:
        """Traite une requête MCP et retourne une réponse."""
        self._log_request(message)

        if message.method == "tools/list":
            result = self._list_tools()
        elif message.method == "tools/call":
            result = self._call_tool(message.params)
        elif message.method == "ping":
            result = {"status": "pong", "server": self.name}
        else:
            result = {"error": f"Méthode inconnue : {message.method}"}

        response = MCPMessage(
            method   = message.method,
            params   = result,
            msg_id   = message.id,
            msg_type = MCPMessageType.RESPONSE
        )
        self._log_response(response)
        return response

    def _list_tools(self) -> dict:
        """Liste tous les outils disponibles."""
        return {
            "tools": [
                {
                    "name":        t.name,
                    "description": t.description,
                    "inputSchema": t.input_schema
                }
                for t in self.tools.values()
            ]
        }

    def _call_tool(self, params: dict) -> dict:
        """Appelle un outil avec ses paramètres."""
        tool_name   = params.get("name")
        tool_params = params.get("arguments", {})

        if tool_name not in self.tools:
            return {"error": f"Outil '{tool_name}' introuvable"}

        try:
            result = self.tools[tool_name].execute(tool_params)
            self.logger.info(f"Outil exécuté : {tool_name}")
            return {"content": result, "isError": False}
        except Exception as e:
            self.logger.error(f"Erreur outil {tool_name} : {e}")
            return {"content": str(e), "isError": True}

    def _log_request(self, msg: MCPMessage):
        self.logs.append({
            "type":      "REQUEST",
            "id":        msg.id,
            "method":    msg.method,
            "timestamp": msg.timestamp
        })
        self.logger.info(f"Requête reçue : {msg.method} #{msg.id}")

    def _log_response(self, msg: MCPMessage):
        self.logs.append({
            "type":      "RESPONSE",
            "id":        msg.id,
            "method":    msg.method,
            "timestamp": msg.timestamp
        })

    def get_logs(self) -> List[dict]:
        return self.logs.copy()


# ══════════════════════════════════════════════════════════════
# MCP CLIENT
# ══════════════════════════════════════════════════════════════

class MCPClient:
    """
    MCP Client : se connecte à un serveur MCP et envoie des requêtes.
    Gère la communication entre le Host et le Server.
    """

    def __init__(self, name: str, server: MCPServer):
        self.name   = name
        self.server = server
        self.logger = logging.getLogger(f"MCPClient:{name}")
        self.logger.info(f"Client connecté au serveur : {server.name}")

    def list_tools(self) -> list:
        """Demande la liste des outils disponibles."""
        msg      = MCPMessage(method="tools/list")
        response = self.server.handle_request(msg)
        return response.params.get("tools", [])

    def call_tool(self, tool_name: str, arguments: dict = {}) -> Any:
        """Appelle un outil sur le serveur."""
        msg = MCPMessage(
            method = "tools/call",
            params = {"name": tool_name, "arguments": arguments}
        )
        response = self.server.handle_request(msg)
        return response.params

    def ping(self) -> bool:
        """Vérifie la connexion au serveur."""
        msg      = MCPMessage(method="ping")
        response = self.server.handle_request(msg)
        return response.params.get("status") == "pong"


# ══════════════════════════════════════════════════════════════
# MCP HOST
# ══════════════════════════════════════════════════════════════

class MCPHost:
    """
    MCP Host : orchestre les clients et serveurs MCP.
    Gère les permissions, l'isolation et la journalisation.
    C'est le point d'entrée principal du système MCP.
    """

    def __init__(self, name: str = "SmartEcommerce-Host"):
        self.name    = name
        self.servers: Dict[str, MCPServer] = {}
        self.clients: Dict[str, MCPClient] = {}
        self.logger  = logging.getLogger(f"MCPHost:{name}")
        self.logger.info(f"Host MCP initialisé : {name}")

    def register_server(self, server: MCPServer):
        """Enregistre un serveur MCP."""
        self.servers[server.name] = server
        self.logger.info(f"Serveur enregistré : {server.name}")

    def create_client(self, client_name: str, server_name: str) -> MCPClient:
        """Crée un client connecté à un serveur."""
        if server_name not in self.servers:
            raise ValueError(f"Serveur '{server_name}' introuvable")
        client = MCPClient(client_name, self.servers[server_name])
        self.clients[client_name] = client
        self.logger.info(f"Client créé : {client_name} → {server_name}")
        return client

    def get_all_logs(self) -> dict:
        """Collecte tous les logs de tous les serveurs."""
        all_logs = {}
        for name, server in self.servers.items():
            all_logs[name] = server.get_logs()
        return all_logs

    def print_status(self):
        """Affiche l'état complet du système MCP."""
        print(f"\n{'='*60}")
        print(f"  MCP HOST : {self.name}")
        print(f"{'='*60}")
        print(f"  Serveurs enregistrés : {len(self.servers)}")
        for name, server in self.servers.items():
            print(f"    - {name} ({len(server.tools)} outils)")
            for tool_name in server.tools:
                print(f"        • {tool_name}")
        print(f"\n  Clients connectés : {len(self.clients)}")
        for name, client in self.clients.items():
            print(f"    - {name} → {client.server.name}")
        print(f"{'='*60}\n")
