from datetime import datetime, timezone
from dateutil import parser
import base64
import os
import json

from app.utils import S3Utils, DynamoDBClient, Common, LoggerService, Heartbeat
from app.config import AppConfig
from app.repostories import MimamoriRepository, AiCamRepository, ConversationRepository, GroupRecordCatalogRepository
from app.functions import get_last_image, create_record_appsync, update_record_appsync
from app.agent import MimamoriAnalyseAgent, RecordCatalogAgent
from app.functions import get_record_catalog

class MimamoriAnalyse:
    def __init__(self):
        self.mimamori_repository = MimamoriRepository()
        self.dynamodb = DynamoDBClient()
        self.mimamori_request_table = AppConfig.MIMAMORI_REQUEST_TABLE
        self.s3 = S3Utils(bucket=AppConfig.ACT_NODE_AI_IMAGE_BUCKET, region=AppConfig.AWS_REGION)
        self.ai_cam_repository = AiCamRepository()
        self.conversation_repository = ConversationRepository()
        self.group_record_catalog_repository = GroupRecordCatalogRepository()
        self.heartbeat = Heartbeat()
        
        
    def run(self, params):
        response = {
            "status": "failed",
            "data": {
                "message": {
                    "role": "assistant",
                    "content": []
                }
            }
        }

        try:
            self.heartbeat.start()
            request_id = Common.generate_id("mimamori_analyse")
            LoggerService.log_info(msg=f"=== Start MimamoriAnalyse request_id: {request_id} ===: {params}")

            if not params.get("gid") or not params.get("task_id") or not params.get("ai_cam_id") or not params.get("key_s3") or not params.get("uid"):
                LoggerService.log_info(msg=f"Missing params: gid, task_id, ai_cam_id, key_s3, uid request_id: {request_id}")
                return response
            
            LoggerService.log_info(msg=f"Step 1 : Get Mimamori Request request_id: {request_id}")
            mimamori_request = self.mimamori_repository.getMimamoriRequest(params.get("gid"), params.get("task_id"))
            
            if not mimamori_request:
                LoggerService.log_info(msg=f"Mimamori Request not found request_id: {request_id}")
                return response
            
            LoggerService.log_info(msg=f"Step 2 : Get Ai Cam request_id: {request_id}")
            ai_cam = self.ai_cam_repository.getAiCam(params.get("gid"), params.get("ai_cam_id"))
            if not ai_cam:
                return response

            LoggerService.log_info(msg=f"Step 4 : Generate System Prompt and User Prompt request_id: {request_id}")
            keys_sample_s3 = mimamori_request.get("requirement").get("images", [])
            system_prompt = MimamoriAnalyseAgent.generate_system_prompt(mimamori_request.get("requirement"))
            user_prompt = MimamoriAnalyseAgent.generate_user_prompt(mimamori_request.get("requirement"), keys_sample_s3)
           
            user_prompt_has_images_sample = MimamoriAnalyseAgent.generate_text_promt_has_images_sample(keys_sample_s3)

            messagesConservePayloadRaw = [{
                "role": "user",
                "content":
                [
                    {"text": user_prompt},
                    {"image": params.get("key_s3")}
                ]
            }]

            LoggerService.log_info(msg=f"Step 5 : Format Conserve Payload request_id: {request_id}")
            messagesConservePayload, images_byte = self.formatConversePayload(messagesConservePayloadRaw, keys_sample_s3)
            messagesConservePayload[0]["content"] = user_prompt_has_images_sample + messagesConservePayload[0]["content"]

            LoggerService.log_info(msg=f"Step 6 : Run Agent, analyse images request_id: {request_id}")
            message_content = MimamoriAnalyseAgent.run({
                "conversation": messagesConservePayload,
                "system_prompt": system_prompt
            })
            
            LoggerService.log_info(msg=f"Step 6 : Run Agent, analyse images, result: {message_content} request_id: {request_id}")

            LoggerService.log_info(msg=f"Step 7 : Generate Readme from Images request_id: {request_id}")
            
            text_readme = MimamoriAnalyseAgent.generate_readme_from_images(message_content, False, {
                "target_camera": ai_cam.get("name") + " - (" + ai_cam.get("record", {}).get("place", [])[0].get("name") + ")"
            })
            response["data"]["message"]["content"]= [{
                "text": text_readme
            }]

            LoggerService.log_info(msg=f"Step 8 : Draw Boxes and Upload to S3 request_id: {request_id}")
            print( f"Step 8 : Draw Boxes and Upload to S3 {len(images_byte)} request_id: {request_id}")
            base64_str = base64.b64encode(images_byte[0]["image"].get("source").get("bytes")).decode("utf-8")
            
            #identityId
            s3_prefix = f"public/{params.get('gid')}"
            now_str, s3_key = Common.draw_boxes_and_upload_to_s3(
                base64_str=base64_str,
                image_data=message_content,
                bucket_name=AppConfig.ACT_NODE_IMAGE_BUCKET,
                s3_prefix=s3_prefix
            )

            LoggerService.log_info(msg=f"Upload s3 draw success: {now_str} request_id: {request_id}")

            LoggerService.log_info(msg=f"Step 9 : Create Record request_id: {request_id}")
            self.createOrUpdateRecord({
                "gid": params.get("gid"),
                "uid": params.get("uid"),
                "ai_cam": ai_cam,
                "result_analyse": {
                    **message_content,
                    "text": text_readme
                },
                "mimamori_request": mimamori_request,
                "image_key": now_str,

            })
    
            response["status"] = "success"
            LoggerService.log_info(msg=f"=== Done MimamoriAnalyse request_id: {request_id} ===")
            
            return response

        except Exception as e:
            import traceback
            LoggerService.log_info(msg=f"Error in MimamoriAnalyse.run : {str(e)} request_id: {request_id}")
            traceback.print_exc()
            response["status"] = "error"
            response["error"] = str(e)

            return response
        
        finally:
            self.heartbeat.stop()

    def formatConversePayload(self, messagesConservePayload, keys_sample_s3):
        messagesConservePayloadTemp = []
        contentConservePayload = []
        images = []
        image_bytes = []
        for messageConservePayload in messagesConservePayload:
            for content in messageConservePayload["content"]:
                if "text" in content:
                    contentConservePayload = [{
                        "text": content['text'],
                    }]

                if "image" in content:
                    image = self.s3.detectImagesFromS3(content["image"])
                    if image:
                        images.append({
                            "text": f"Image {len(keys_sample_s3) + 1}",
                        })
                        images.append(content["image"])
                        contentConservePayload.append(image)
                        image_bytes.append(image)
            
            messagesConservePayloadTemp.append({"role": messageConservePayload["role"], "content": contentConservePayload})
            contentConservePayload = []
        
        return (messagesConservePayloadTemp, image_bytes)

    
    def createOrUpdateRecord(self, payload):
        """
        Create or update a record in the MimamoriAnalyseRepository.
        """
        record = self.get_record(payload)
        if not record:
            LoggerService.log_info(f"record not found")
            return {}

        LoggerService.log_info(f"record : {record}")

        now = datetime.now(timezone.utc)
        record_update_time_str = self.get_record_update_time(payload, now)
        record_id_from_mimamori = self.get_record_id_from_mimamori(payload)
        LoggerService.log_info(f"record_update_time_str : {record_update_time_str} -  record_id_from_mimamori: {record_id_from_mimamori}")

        record_res = {}
        if record_id_from_mimamori and self.is_same_day(now, record_update_time_str):
            LoggerService.log_info(f" == update_record_appsync == ")
            record_res = update_record_appsync({
                "record_id": record_id_from_mimamori,
                "gid": payload.get("gid"),
                "uid": payload.get("uid"),
                "appsync_params": record
            })
        else:
            LoggerService.log_info(f" == create_record_appsync == ")
            record_res = create_record_appsync({
                    "gid": payload.get("gid"),
                    "uid": payload.get("uid"),
                    "appsync_params": record
                })

        if not record_res:
            LoggerService.log_info("Create or update record error")
            print("Create or update record error")
            return
        
        LoggerService.log_info(f"Create or update record res: {record_res}")

        #update mimamori request
        self.update_mimamori(payload, record_res, now)
    
    def get_record_update_time(self, payload, now):
        cameras =  payload.get("mimamori_request").get("requirement").get("cameras")
        for camera in cameras:
            if camera.get("ai_cam_id") == payload.get("ai_cam").get("ai_cam_id"):
                return camera.get("record_update_time") or now.isoformat()
        
        return now.isoformat()
    
    def get_record_id_from_mimamori(self, payload):
        cameras =  payload.get("mimamori_request").get("requirement").get("cameras")
        for camera in cameras:
            if camera.get("ai_cam_id") == payload.get("ai_cam").get("ai_cam_id"):
                return camera.get("record_id")
        
        return None

    def update_mimamori(self, payload: dict, record: dict, now: datetime) -> None:
        """
        Update the mimamori request with the latest record_id and record_update_time
        for the matching camera in the requirement.cameras list.
        """
        mimamori_req = payload.get("mimamori_request", {})
        requirement = mimamori_req.get("requirement", {})
        cameras = requirement.get("cameras", [])

        ai_cam_id = payload.get("ai_cam", {}).get("ai_cam_id")

        # Update the matching camera entry
        updated_cameras = [
            {
                **camera,
                "record_id": record.get("id"),
                "record_update_time": now.isoformat(),
            }
            if camera.get("ai_cam_id") == ai_cam_id
            else camera
            for camera in cameras
        ]

        # Build the update payload
        updates = {
            "requirement": {
                **requirement,
                "cameras": updated_cameras,
            }
        }

        # Persist the update
        self.mimamori_repository.update_mimamori_request(
            {
                "gid": payload.get("gid"),
                "id": mimamori_req.get("id"),
            },
            updates,
        )

    def is_same_day(self, now, record_update_time_str):
        # Parse and ensure timezone
        dt = parser.parse(record_update_time_str)

        # If dt is naive, assign UTC timezone
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)

        # Convert to UTC for comparison
        dt_utc = dt.astimezone(timezone.utc)
        LoggerService.log_info(f"is_same_day : {dt_utc.date() == now.date()}")

        # Compare date in the same timezone
        return (dt_utc.date() == now.date())

    def get_record(self, payload):
        record_item = self.get_record_item(payload)
        LoggerService.log_info(f"get_record_item record_item : {record_item}")
        
        if not record_item:
            print("record_item not found")
            LoggerService.log_info(f"record_item not found")
            return {}

        record_item = [Common.convert_decimals_to_native(item) for item in record_item]

        record_sample = self.read_record_json()
        LoggerService.log_info(f"record_sample : {record_sample}")
        # update name_b type device
        record_sample["activity"]["name_b"] = payload.get("mimamori_request").get("requirement").get("title")

        # add place
        if payload.get("ai_cam"):
            place = payload.get("ai_cam").get("record").get("place")
            record_sample["place"] = Common.convert_decimals_to_native(place)
        
        #add record item
        if record_item and record_sample["record_item"]:
            record_sample["record_item"].extend(record_item)
            LoggerService.log_info(f"extend record_item : {record_item}")

        
        # add image
        if payload.get("image_key"):
            record_sample["images"].append({
                "key": payload.get("image_key"),
                "state": "uploaded",
                "thumbnailKey": payload.get("image_key"),
                "thumbnailState": "uploaded"
            })
        
        # add note
        if payload.get("result_analyse") and payload.get("result_analyse").get("text"):
            record_sample["memo"] = {
                "text": payload.get("result_analyse").get("text").replace("[", "(").replace("]", ")"),
                "state": "inactive"
            }
        
        return record_sample

    def read_record_json(self):
        # Vị trí file .py hiện tại: app/services/
        base_dir = os.path.dirname(os.path.dirname(__file__))  # về thư mục app/
        json_path = os.path.join(base_dir, "data", "record.json")

        with open(json_path, "r", encoding="utf-8") as f:
            record = json.load(f)

        return record
    
    def get_record_item(self, payload):
        # Get record catalog name list
        group_record_catalog_list = get_record_catalog({
                "gid": payload.get("gid"),
                "uid": payload.get("uid"),
        })

        group_record_catalog_name_list = [{"name": item.get("name"), "c_name": item.get("c_name"), "id": item.get("id")} for item in group_record_catalog_list]

        # Get metrics from mimamori request
        metrics = payload.get("result_analyse").get("metrics") or []
        LoggerService.log_info(f"result_analyse metrics : {metrics}")

        # Analyse to get record item and record catalog
        result = RecordCatalogAgent.run({
            "record_catalog_list": group_record_catalog_name_list,
            "metrics": metrics
        })

        record_item = []
        # create group record catalog
        if result.get("unmatched_names"):
            res = self.group_record_catalog_repository.create_multi(result.get("unmatched_names"), payload)
            record_item = res
            LoggerService.log_info(f"result create group record catalog : {res}")
        
        # add value from metrics matched to record item
        matched = result.get("matched_names") or []
        LoggerService.log_info(f"result matched_names : {matched}")
        matched_map = {item["id"]: item for item in matched}

        print("matched_map", matched_map)
        LoggerService.log_info(f"matched_map : {matched_map}")

        for g in group_record_catalog_list:
            g_id = g.get("id")
            if g_id in matched_map:
                item = matched_map[g_id]
                g["value"] = item["value"]
                record_item.append(g)
        
        # Remove 'id' from every object in record_item if it exists
        record_item = [{k: v for k, v in item.items() if k not in {"region", "farm_type", "data", "explain", "info", "gid"}} for item in record_item]

        return record_item

