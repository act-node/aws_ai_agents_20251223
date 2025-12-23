import boto3
import logging
from botocore.exceptions import ClientError
from datetime import datetime, timezone
import uuid
import os

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

from app.config import AppConfig

class DynamoDBClient:
    def __init__(self):
        self.region = AppConfig.AWS_REGION
        self.dynamodb = boto3.resource("dynamodb", region_name=self.region)
        self.client = boto3.client("dynamodb", region_name=self.region)

    # ------------------------
    # Helper utilities
    # ------------------------
    @staticmethod
    def now_iso():
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def now_iso_with_offset(base_time: str, offset_seconds: int):
        """Create ISO timestamp with offset from base time"""
        from datetime import datetime, timezone, timedelta
        base_dt = datetime.fromisoformat(base_time.replace('Z', '+00:00'))
        offset_dt = base_dt + timedelta(seconds=offset_seconds)
        return offset_dt.isoformat()

    @staticmethod
    def generate_id(prefix: str = None):
        if prefix:
            return f"{prefix}#{uuid.uuid4()}"
        else:
            return uuid.uuid4()

    # ------------------------
    # Basic CRUD operations
    # ------------------------
    def put_item(self, table_name: str, item: dict):
        try:
            table = self.dynamodb.Table(table_name)
            table.put_item(Item=item)

            logger.info(f"✅ Put item into {table_name}: {item}")

            return {"ok": True, "item": item}
        except ClientError as e:
            logger.error(f"❌ put_item error: {e}")
            return {"ok": False, "error": str(e)}

    def get_item(self, table_name: str, key: dict):
        try:
            table = self.dynamodb.Table(table_name)
            resp = table.get_item(Key=key)

            return resp.get("Item")

        except ClientError as e:
            logger.error(f"❌ get_item error: {table_name, key} - {e}")
            return None

    def update_item(self, table_name: str, key: dict, updates: dict):
        try:
            table = self.dynamodb.Table(table_name)

            update_expr = "SET " + ", ".join(f"#{k}=:{k}" for k in updates.keys())
            expr_attr_names = {f"#{k}": k for k in updates.keys()}
            expr_attr_vals = {f":{k}": v for k, v in updates.items()}

            table.update_item(
                Key=key,
                UpdateExpression=update_expr,
                ExpressionAttributeNames=expr_attr_names,
                ExpressionAttributeValues=expr_attr_vals,
            )

            logger.info(f"✅ Updated {table_name} {key} with {updates}")

            return {"ok": True}
        except ClientError as e:
            logger.error(f"❌ update_item error: {e}")
            return {"ok": False, "error": str(e)}

    def delete_item(self, table_name: str, key: dict):
        try:
            table = self.dynamodb.Table(table_name)

            table.delete_item(Key=key)

            logger.info(f"🗑️ Deleted item {key} from {table_name}")

            return {"ok": True}
        except ClientError as e:
            logger.error(f"❌ delete_item error: {e}")
            return {"ok": False, "error": str(e)}

    # ------------------------
    # Specialized operations
    # ------------------------
    def create_conversation(self, domain: str):
        conversation_id = self.generate_id("conv")
        item = {
            "conversationId": conversation_id,
            "domain": domain,
            "collectedSlots": {},
            "missingSlots": [],
            "status": "IN_PROGRESS",
            "created_at": self.now_iso(),
            "updated_at": self.now_iso(),
        }
        return self.put_item("Conversations", item)

    def create_message(self, conversation_id: str, role: str, content: str, toolUse=None, toolResult=None):
        item = {
            "conversationId": conversation_id,
            "timestamp": self.now_iso(),
            "role": role,
            "content": content,
        }
        if toolUse:
            item["toolUse"] = toolUse
        if toolResult:
            item["toolResult"] = toolResult
        return self.put_item("Messages", item)

    def create_task(self, conversation_id: str, domain: str, data: dict):
        task_id = self.generate_id("task")
        item = {
            "taskId": task_id,
            "conversationId": conversation_id,
            "domain": domain,
            "schemaVersion": data.get("schemaVersion", "1.0"),
            "sources": data.get("sources", {}),
            "requirements": data.get("requirements", {}),
            "customFields": data.get("customFields", {}),
            "metrics": data.get("metrics", []),
            "thresholds": data.get("thresholds", {}),
            "status": "PENDING",
            "createdAt": self.now_iso(),
            "updatedAt": self.now_iso(),
        }
        return self.put_item("Tasks", item)

    def create_result(self, task_id: str, data: dict):
        result_id = self.generate_id("result")
        item = {
            "resultId": result_id,
            "taskId": task_id,
            "url": data.get("url"),
            "analysis": data.get("analysis", {}),
            "model": data.get("model", "nova-lite-v1"),
            "createdAt": self.now_iso(),
        }
        return self.put_item("Result", item)

    def query(self, table_name: str, key_condition: dict):
        """Query items with HASH key only (for composite keys)"""
        try:
            table = self.dynamodb.Table(table_name)
            
            # Build KeyConditionExpression for HASH key
            key_expr = f"{list(key_condition.keys())[0]} = :{list(key_condition.keys())[0]}"
            expr_vals = {f":{k}": v for k, v in key_condition.items()}
            
            response = table.query(
                KeyConditionExpression=key_expr,
                ExpressionAttributeValues=expr_vals
            )
            
            return response.get('Items', [])
            
        except ClientError as e:
            logger.error(f"❌ query error: {e}")
            return []
    
    def query_index(self, table_name: str, index_name: str, key_condition: dict):
        """Query items with HASH key only (for composite keys)"""
        try:
            table = self.dynamodb.Table(table_name)
            
            # Build KeyConditionExpression for HASH key
            key_expr = " AND ".join(f"#{k}=:{k}" for k in key_condition.keys())
            expr_vals = {f":{k}": v for k, v in key_condition.items()}  
            expr_name = {f"#{k}": k for k in key_condition.keys()}  
            print("index_name", index_name)
            print("key_expr", key_expr)
            print("expr_vals", expr_vals)

            
            response = table.query(
                IndexName=index_name,
                KeyConditionExpression=key_expr,
                ExpressionAttributeNames=expr_name,
                ExpressionAttributeValues=expr_vals
            )

            
            return response.get('Items', [])
            
        except ClientError as e:
            logger.error(f"❌ query error: {e}")
            return []

    def batch_write_item(self, table_name: str, items: list):
        """Batch write multiple items (max 25 items per request)"""
        try:
            table = self.dynamodb.Table(table_name)
            
            # DynamoDB batch_write_item can handle max 25 items
            batch_size = 25
            results = []
            
            for i in range(0, len(items), batch_size):
                batch = items[i:i + batch_size]
                
                # Prepare batch write request
                request_items = {
                    table_name: [
                        {"PutRequest": {"Item": item}} for item in batch
                    ]
                }
                
                response = self.dynamodb.batch_write_item(RequestItems=request_items)
                results.append(response)
                
                logger.info(f"✅ Batch wrote {len(batch)} items to {table_name}")
            
            return results
            
        except ClientError as e:
            logger.error(f"❌ batch_write_item error: {e}")
            return None
