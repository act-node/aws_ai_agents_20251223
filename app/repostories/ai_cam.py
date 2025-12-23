# ===== mimamori_system/conversation_manager.py =====
import sys
import os
sys.path.append(os.path.dirname(__file__))

import logging
from typing import Dict, List, Any

from app.config import AppConfig
from app.utils import DynamoDBClient

class AiCamRepository:
    def __init__(self):
        self.conversation_history: List[Dict[str, Any]] = []
        self.logger = logging.getLogger(__name__)
        self.dynamodb = DynamoDBClient()
        self.group_ai_cam = AppConfig.APP_MSTR_GROUP_AI_CAM_TABLE

    def getAiCam(self, gid, ai_cam_id):
        return self.dynamodb.get_item(self.group_ai_cam, {"ai_cam_id": ai_cam_id, "gid": gid})
    
    def getAiCamIndex(self, index_name, key_condition):
        return self.dynamodb.query_index(self.group_ai_cam, index_name, key_condition)
