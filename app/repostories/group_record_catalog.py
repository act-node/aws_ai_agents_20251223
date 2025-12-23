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

class GroupRecordCatalogRepository:
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.db_client = DynamoDBClient()
        self.group_record_catalog = AppConfig.GROUP_RECORD_CATALOG_TABLE

    def create_multi(self, group_catalogs, params):
        if not group_catalogs:
            return []

        items = []
        for i, group_catalog in enumerate(group_catalogs):
            items.append({
                "id": str(self.db_client.generate_id()),
                "gid": params.get("gid"),
                **group_catalog,
            })
            
        res =  self.db_client.batch_write_item(self.group_record_catalog, items)

        if(len(res) > 0 and res[0].get("UnprocessedItems") == {}):
            return items
