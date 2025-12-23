from datetime import datetime, timedelta, timezone
from app.utils import S3Utils, DynamoDBClient, Common, get_logger, LoggerService, Heartbeat
from app.config import AppConfig
from app.repostories import MimamoriRepository, AiCamRepository, ConversationRepository
from app.agent import MimamoriRequestAgent
from app.agent import ConversationNameAgent
from app.functions import get_last_image, notify_ai_agent_cam_test
from app.agent import MimamoriAnalyseAgent
import base64

class MimamoriAnalysePreview:
    def __init__(self):
        self.mimamori_repository = MimamoriRepository()
        self.dynamodb = DynamoDBClient()
        self.mimamori_request_table = AppConfig.MIMAMORI_REQUEST_TABLE
        self.s3 = S3Utils(bucket=AppConfig.ACT_NODE_AI_IMAGE_BUCKET, region=AppConfig.AWS_REGION)
        self.ai_cam_repository = AiCamRepository()
        self.conversation_repository = ConversationRepository()
        self.heartbeat = Heartbeat()
        
    def run(self, params):
        response = {
            "status": "failed",
            "data": {
                "gid" : None,
                "task_id": None,
                "conversation_id": None,
                "message": {
                    "role": "assistant",
                    "content": []
                }
            }
        }

        try:
            self.heartbeat.start()
            request_id = Common.generate_id("mimamori_analyse_preview")
            LoggerService.log_info(msg=f"Start MimamoriAnalysePreview: {params} request_id: {request_id}")
            if not params.get("gid") or not params.get("task_id") or not params.get("ai_cam_id"):
                LoggerService.log_info(msg=f"Missing params: gid, task_id, ai_cam_id, identityId === request_id: {request_id}", )
                return response
            
            response["data"]["gid"] = params.get("gid")
            response["data"]["task_id"] = params.get("task_id")
            response["data"]["conversation_id"] = params.get("conversation_id")
            
            LoggerService.log_info(msg=f"Step 1 : Get Mimamori Request request_id: {request_id}")
            mimamori_request = self.mimamori_repository.getMimamoriRequest(params.get("gid"), params.get("task_id"))
            
            if not mimamori_request:
                LoggerService.log_info(msg=f"Mimamori Request not found request_id: {request_id}")
                return response
            
            LoggerService.log_info(msg=f"Step 2 : Get Ai Cam request_id: {request_id}")
            ai_cam = self.ai_cam_repository.getAiCam(params.get("gid"), params.get("ai_cam_id"))
            if not ai_cam:
                return response
            
            LoggerService.log_info(msg=f"Step 3 : Get Last Image request_id: {request_id}")
            keys_s3 = get_last_image({
                "bucket": AppConfig.ACT_NODE_AI_IMAGE_BUCKET,
                "group_code": ai_cam.get("group_code"),
                "key": ai_cam.get("key"),
                "file_format": ai_cam.get("file_format"),
                "gid": params.get("gid"),
                "uid": params.get("uid"),
                "to_time": datetime.now(timezone.utc)
            })

            if not keys_s3:
                response["data"]["message"]["content"]= [{
                    "text": "画像が見つかりません。カメラをもう一度確認してください。"
                }]
                response["status"] = "success"

                return self.responseSubcription(response)
            
            LoggerService.log_info(msg=f"Step 4 : Generate System Prompt and User Prompt request_id: {request_id}")
            keys_sample_s3 = mimamori_request.get("requirement").get("images", [])
            
            system_prompt = MimamoriAnalyseAgent.generate_system_prompt(mimamori_request.get("requirement"))
            user_prompt = MimamoriAnalyseAgent.generate_user_prompt(mimamori_request.get("requirement"), keys_sample_s3)
            
            user_prompt_has_images_sample = MimamoriAnalyseAgent.generate_text_promt_has_images_sample(keys_sample_s3)

            messagesConservePayloadRaw = [{
                "role": "user",
                "content":
                [{"image": key} for key in keys_s3] + 
                 [{"text": user_prompt}]
                 
            }]

            LoggerService.log_info(msg=f"Step 5 : Format Conserve Payload request_id: {request_id}")
            messagesConservePayload, images_byte = self.formatConversePayload(messagesConservePayloadRaw, keys_sample_s3)
            messagesConservePayload[0]["content"] = user_prompt_has_images_sample + messagesConservePayload[0]["content"]

            LoggerService.log_info(msg=f"Step 6 : Run Agent, analyse images request_id: {request_id}")
            message_content = MimamoriAnalyseAgent.run({
                "conversation": messagesConservePayload,
                "system_prompt": system_prompt
            })

            LoggerService.log_info(msg=f"Step 6.1 : Run Agent, analyse images, result: {message_content} request_id: {request_id}")

            LoggerService.log_info(msg=f"Step 7 : Generate Readme from Images request_id: {request_id}")
            response["data"]["message"]["content"]= [{
                "text": MimamoriAnalyseAgent.generate_readme_from_images(message_content, True, {
                    "target_camera": ai_cam.get("name") + " - (" + ai_cam.get("record", {}).get("place", [])[0].get("name") + ")"
                })
            }]

            LoggerService.log_info(msg=f"Step 7.1 : content: {response['data']['message']['content']} request_id: {request_id}")

            if message_content.get("metrics", {}) == {}:
                LoggerService.log_info(msg=f"Step 7 : Generate Readme from Images, no metrics found request_id: {request_id}")

                response["data"]["message"]["content"].append({
                    "text": "AI呼び出しエラーが発生しました。もう一度お試しください。"
                })

                response["status"] = "success"

                return self.responseSubcription(response)

            LoggerService.log_info(msg=f"Step 8 : Draw Boxes and Upload to S3 request_id: {request_id}")
            print( f"Step 8 : Draw Boxes and Upload to S3 {len(images_byte)}")
            base64_str = base64.b64encode(images_byte[0]["image"].get("source").get("bytes")).decode("utf-8")
            
            #identityId
            # s3_prefix = f"public/mimamorianalyse-preview"
            s3_prefix = f"public/{params.get('gid')}"
            now_str, s3_key = Common.draw_boxes_and_upload_to_s3(
                base64_str=base64_str,
                image_data=message_content,
                bucket_name=AppConfig.ACT_NODE_IMAGE_BUCKET,
                s3_prefix=s3_prefix
            )

            if s3_key:
                response["data"]["message"]["content"].append({
                    "image": s3_key
                })
                LoggerService.log_info(msg=f"Step 8 : Draw Boxes and Upload to S3, image uploaded: {s3_key} request_id: {request_id}")
                    
            LoggerService.log_info(msg=f"Step 9 : Create Message in Conversation Repository request_id: {request_id}")
            self.conversation_repository.create_message(params.get("conversation_id"), {
                "role": "assistant",
                "content": response["data"]["message"]["content"]
            })

            self.responseSubcription(response)

            response = Common.convert_decimals_to_native(response)
            response["status"] = "success"
            LoggerService.log_info(msg=f"=== Done MimamoriAnalysePreview request_id: {request_id} ===")
            
            return response

        except Exception as e:
            import traceback
            LoggerService.log_error(e, msg=f"Error in MimamoriAnalysePreview.run request_id: {request_id} : " + str(e))
            #LoggerUtils.info(f"Error in MimamoriAnalyse.run:: {e}")
            traceback.print_exc()
            response["status"] = "error"
           # response["data"] = None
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
                    contentConservePayload.append({
                        "text": content['text'],
                    })

                if "image" in content:
                    image = self.s3.detectImagesFromS3(content["image"])
                    if image:
                        images.append({
                            "text": f"Image {len(keys_sample_s3)}: "
                        })
                        images.append(content["image"])
                        contentConservePayload.append(image)
                        image_bytes.append(image)
            
            messagesConservePayloadTemp.append({"role": messageConservePayload["role"], "content": contentConservePayload})
            contentConservePayload = []
        
        return (messagesConservePayloadTemp, image_bytes)
   
    def responseSubcription(self, response):
        """
        Notify the AI agent about the assistant's response and return the response.
        """
        notify_ai_agent_cam_test(
            conversation_id=response["data"]["conversation_id"],
            role="assistant",
            content=response["data"]["message"]["content"]
        )
        return response