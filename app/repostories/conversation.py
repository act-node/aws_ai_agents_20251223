# ===== mimamori_system/conversation_manager.py =====
import sys
import os
sys.path.append(os.path.dirname(__file__))
from datetime import datetime, timezone

import uuid
import json
import logging
from datetime import datetime, timezone
from typing import Dict, List, Any

from config import AppConfig
from utils import DynamoDBClient

class ConversationRepository:
    """会話履歴の管理クラス"""
    
    def __init__(self):
        self.conversation_history: List[Dict[str, Any]] = []
        self.logger = logging.getLogger(__name__)
        self.db_client = DynamoDBClient()
        self.mimamori_messages_table = AppConfig.MIMAMORI_MESSAGES_TABLE
        self.mimamori_conversation_table = AppConfig.MIMAMORI_CONVERSATION_TABLE

    def get_conversation_by_gid(self, gid):
        if not gid:
            return
            
        return self.db_client.query(self.mimamori_conversation_table, {"gid": gid})

    def get_conversation(self, conversationId):
        if not conversationId:
            return

        return self.db_client.get_item(self.mimamori_messages_table, {"conversation_id": conversationId})

    def create_conversation(self, payload):
        if not payload.get("gid") or not payload.get("uid"):
            return
        
        conversation_id = payload.get("conversation_id", str(uuid.uuid4()))

        conversation = {
            "gid": payload.get("gid"),
            "id": conversation_id,
            "uid": payload.get("uid"),
            "time_s": datetime.now(timezone.utc).isoformat(),
            "status": "IN_PROGRESS",
        }

        result = self.db_client.put_item(self.mimamori_conversation_table, conversation)
        # Return only the item object, not the full DynamoDB response
        return result.get("item") if result and result.get("ok") else None
    
    def update_conversation(self, conversation_id, gid, data):
        if not conversation_id or not data:
            return

        return self.db_client.update_item(self.mimamori_conversation_table, {"id": conversation_id, "gid": gid}, data)

    def get_messages(self, conversation_id):
        if not conversation_id:
            return

        return self.db_client.query(self.mimamori_messages_table, {"conversation_id": conversation_id})

    def create_message(self, conversation_id, data):
        if not conversation_id or not data:
            return
        
        nowISO = self.db_client.now_iso()
        message = {
            "conversation_id": conversation_id,
            "id": str(self.db_client.generate_id()),
            "role": data["role"],
            "content": data["content"],
            "type_time": nowISO,
            "time_s": nowISO,
            "createdAt": nowISO,
            "updatedAt": nowISO,
        }

        return self.db_client.put_item(self.mimamori_messages_table, message)

    def add_messages(self, conversation_id, messages):
        if not conversation_id or not messages:
            return

        items = []
        base_time = self.db_client.now_iso()
        for i, message in enumerate(messages):
            offset_seconds = 30 ## 30 seconds per message
            nowISO = self.db_client.now_iso_with_offset(base_time, offset_seconds)
            items.append({
                "conversation_id": conversation_id,
                "id": str(self.db_client.generate_id()),
                "role": message["role"],
                "content": message["content"],
                "type_time": nowISO,
                "time_s": nowISO,
                "createdAt": nowISO,
                "updatedAt": nowISO,
            })
            
        return self.db_client.batch_write_item(self.mimamori_messages_table, items)
