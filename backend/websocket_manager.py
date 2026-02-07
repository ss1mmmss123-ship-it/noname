from typing import Dict, Set
from fastapi import WebSocket
import json
import logging

logger = logging.getLogger(__name__)

class ConnectionManager:
    def __init__(self):
        # game_id -> set of websockets
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        # websocket -> telegram_id
        self.connection_users: Dict[WebSocket, int] = {}

    async def connect(self, websocket: WebSocket, game_id: str, telegram_id: int):
        await websocket.accept()
        
        if game_id not in self.active_connections:
            self.active_connections[game_id] = set()
        
        self.active_connections[game_id].add(websocket)
        self.connection_users[websocket] = telegram_id
        
        logger.info(f"User {telegram_id} connected to game {game_id}")

    def disconnect(self, websocket: WebSocket, game_id: str):
        if game_id in self.active_connections:
            self.active_connections[game_id].discard(websocket)
            
            if not self.active_connections[game_id]:
                del self.active_connections[game_id]
        
        telegram_id = self.connection_users.pop(websocket, None)
        logger.info(f"User {telegram_id} disconnected from game {game_id}")

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        try:
            await websocket.send_text(json.dumps(message))
        except Exception as e:
            logger.error(f"Error sending personal message: {e}")

    async def broadcast_to_game(self, game_id: str, message: dict):
        if game_id not in self.active_connections:
            return
        
        disconnected = set()
        for connection in self.active_connections[game_id]:
            try:
                await connection.send_text(json.dumps(message))
            except Exception as e:
                logger.error(f"Error broadcasting to connection: {e}")
                disconnected.add(connection)
        
        # Clean up disconnected connections
        for conn in disconnected:
            self.disconnect(conn, game_id)

    async def send_game_update(self, game_id: str, event_type: str, data: dict):
        message = {
            "type": event_type,
            "data": data
        }
        await self.broadcast_to_game(game_id, message)

manager = ConnectionManager()
