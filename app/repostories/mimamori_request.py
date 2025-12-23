# ===== mimamori_system/conversation_manager.py =====
import sys
import os
sys.path.append(os.path.dirname(__file__))
from datetime import datetime, timezone
import logging
from datetime import datetime, timezone
from typing import Dict, List, Any

from app.config import AppConfig
from app.utils import DynamoDBClient, LoggerService, Common

class MimamoriRepository:
    """会話履歴の管理クラス"""
    
    def __init__(self):
        self.conversation_history: List[Dict[str, Any]] = []
        self.logger = logging.getLogger(__name__)
        self.dynamodb = DynamoDBClient()
        self.mimamori_request_table = AppConfig.MIMAMORI_REQUEST_TABLE

    def createOrUpdateMimamoriRequest(self, args, params):
        print("Start createOrUpdateMimamoriRequest")
        LoggerService.log_info("Start createOrUpdateMimamoriRequest")

        task_id = params.get("task_id")
        LoggerService.log_info(f"task_id ==> {task_id}")

        LoggerService.log_info(f"params ==> {params}")

        if not task_id:
            existing_task = None
        else:
            existing_task = self.dynamodb.get_item(self.mimamori_request_table, {
                "gid": params.get("gid"), 
                "id": task_id
            })

        try:
            if existing_task:
                return self.updateMimamoriRequest(args, params, existing_task)
                
            return self.createMimamoriRequest(args, params)

        except Exception as e:
            print(f"Error in createOrUpdateMimamoriRequest: {e}")
            LoggerService.log_info( f"Error in createOrUpdateMimamoriRequest: {e}")
            return None

    def getMimamoriRequestByConversationId(self, conversation_id, gid):
        items = self.getMimamoriRequestByGid(gid)
        
        if not items:
            return []
        
        return self.filterMimamoriRequestByConversationId(conversation_id, items)
    
    def getMimamoriRequestByGid(self, gid):
        return self.dynamodb.query(self.mimamori_request_table, {"gid": gid})
    
    def filterMimamoriRequestByConversationId(self, conversation_id, list):
        if not list:
            return []
        
        return [item for item in list if item.get("conversation_id") == conversation_id]

    def has_monitoring_enabled(self, args):
        has_camera = False
        has_monitoring_target = False
        has_data = False
        has_alert = False

        if args.get("monitoring_target") and len(args.get("monitoring_target", [])) > 0:
            has_monitoring_target = True

        if args.get("cameras") and len(args.get("cameras", [])) > 0:
            has_camera = True

        if args.get("data_record") and len(args.get("data_record", [])) > 0:
            has_data = True

        if args.get("alert") and len(args.get("alert", [])) > 0:
            has_alert = True

        return has_camera and has_monitoring_target and has_data and has_alert

    def createMimamoriRequest(self, args, params):
        now_iso = self.dynamodb.now_iso()
        task_id = str(self.dynamodb.generate_id())
        
        new_task = {
            "id": task_id,
            "conversation_id": params.get("conversation_id"),
            "gid": params.get("gid"), 
            "uid": params.get("uid"),
            "requirement": args,
            "status": "inactive",
            "collect_status": "pending",
            "time_s": now_iso,
            "created_at": now_iso,
            "updated_at": now_iso,
        }

        new_task = Common.convert_float_to_decimal(new_task)

        return self.dynamodb.put_item(self.mimamori_request_table, new_task).get("item")

    def updateMimamoriRequest(self, args, params, existing_task):
        # Use composite key: conversation_id (HASH) + id (RANGE)
        now_iso = self.dynamodb.now_iso()
        task_id = existing_task.get("id")
        old_cameras = existing_task.get("requirement", {}).get("cameras", [])
        new_cameras = args.get("cameras", [])
        merge_camera = self.handle_merge_camera(old_cameras, new_cameras)

        requirement = {
            **existing_task.get("requirement", {}),
            **args,
            "cameras": merge_camera,
        }

        print("existing_task ==> ", existing_task)

        print("requirement ==> ", requirement)

        hasMonitoringEnabled = self.has_monitoring_enabled(requirement)
        print("hasMonitoringEnabled ==> ", "completed" if hasMonitoringEnabled else "pending")
        
        updates = {
            "requirement": requirement,
            "collect_status": "completed" if hasMonitoringEnabled else "pending",
            "updatedAt": now_iso,
            "uid": params.get("uid"),
        }
        
        self.update_mimamori_request({
            "gid": params.get("gid"),
            "id": task_id
        }, updates)

        return self.dynamodb.get_item(self.mimamori_request_table, {
            "gid": params.get("gid"), 
            "id": task_id
        })
    
    def handle_merge_camera(self, old_cameras, new_cameras):
        if not old_cameras:
            return new_cameras
        
        if not new_cameras:
            return old_cameras
        
        merged_cameras = []
        for new_camera in new_cameras:
            found = False
            for old_camera in old_cameras:
                if old_camera.get("ai_cam_id") == new_camera.get("ai_cam_id"):
                    merged_cameras.append({**old_camera, **new_camera})
                    found = True
                    break
            if not found:
                merged_cameras.append(new_camera)
        
        return merged_cameras
    
    def update_mimamori_request(self, params, data):
        data = Common.convert_float_to_decimal(data)

        self.dynamodb.update_item(self.mimamori_request_table, {
            "gid": params.get("gid"),
            "id": params.get("id")
        }, data)

    
    def getMimamoriRequest(self, gid, id):
        return self.dynamodb.get_item(self.mimamori_request_table, {"id": id, "gid": gid})
