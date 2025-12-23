import sys
import os
import logging
from decimal import Decimal

sys.path.append(os.path.dirname(__file__))

from datetime import datetime, timezone
from app.utils import S3Utils, DynamoDBClient, Common, get_logger, LoggerService, Heartbeat
from app.config import AppConfig
from app.repostories import ConversationRepository, MimamoriRepository
from app.agent import MimamoriRequestAgent
from app.agent import ConversationNameAgent

from app.functions import Authorization, notify_ai_agent_mimamori_chat

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(message)s")

class MimamoriGenerator:
    def __init__(self):
        self.conversation_repository = ConversationRepository()
        self.mimamori_repository = MimamoriRepository()
        self.dynamodb = DynamoDBClient()
        self.mimamori_request_table = AppConfig.MIMAMORI_REQUEST_TABLE
        self.s3 = S3Utils(AppConfig.ACT_NODE_IMAGE_BUCKET)
        self.heartbeat = Heartbeat()

    def run(self, params):
        messagesConservePayloadRaw = []
        response = {
            "mimamori_req" : None,
            "message": None,
            "status": "failed",
            "conversation": None
        }

        request_id = Common.generate_id("mimamori_generator")
        ##LoggerUtils.info(f"Start create mimamori request")
        LoggerService.log_info(f" === Start create mimamori request === request_id: {request_id}")
        
        try:
            if not params["gid"]:
                return response
            
            if not Authorization.is_user_in_group(params):
                response["message"] = "Unauthorized"
                LoggerService.log_info(f"Unauthorized: user not in group request_id: {request_id}")

                return response
            
            # Step 1: Get or create conversation
            LoggerService.log_info(f"=== Start step 1 getConversation === request_id: {request_id}")
            conversation = self.getConversation(params)

            if not conversation:
                response["message"] = "Conversation not found"
                LoggerService.log_info(f"Conversation not found: {conversation.get('id')} request_id: {request_id}")
                return response

            # Step 2: Create new message to conversation
            LoggerService.log_info(f"=== Start step 2 create_message === request_id: {request_id}")
            self.conversation_repository.create_message(conversation.get("id"), {
                "role": params["message"]["role"],
                "content": params["message"]["content"]
            })
            
            # Step 3: Add prompt edit section
            LoggerService.log_info(f"=== Start step 3 addPromptEditSection === request_id: {request_id}")
            newMessage = self.addPromptEditSection(params)

            messagesConservePayloadRaw.append(newMessage)

            # Step 4: Format conversation payload
            LoggerService.log_info(f"=== Start step 4 formatConversePayload === request_id: {request_id}")
            messagesConservePayload, images_raw = self.formatConversePayload(messagesConservePayloadRaw)
            LoggerService.log_info(f"images_raw: {images_raw} request_id: {request_id}")

            state = {
                "gid": params.get("gid"),
                "conversation_id": conversation.get("id"),
                "uid": params.get("uid")
            }

            # Step 5: Call strands agent
            LoggerService.log_info(f"=== Start step 5 run MimamoriRequestAgent === request_id: {request_id}")
            message_content = MimamoriRequestAgent.run({
                "session_id": conversation.get("id"),
                "state": state,
                "conversation": messagesConservePayload
            })

            # Step 6: Add new message to conversation
            LoggerService.log_info(f"=== Start step 6 create_message === request_id: {request_id}")
            self.conversation_repository.create_message(conversation.get("id"), {
                "role": "assistant",
                "content": message_content
            })

            response["message"] = {
                "role": "assistant",
                "content": message_content
            }
            
            # Step 7: Get mimamori request
            LoggerService.log_info(f"=== Start step 7 getMimamoriRequestByConversationId === request_id: {request_id}")
            mimamori_req = self.mimamori_repository.getMimamoriRequestByConversationId(conversation.get("id"), params.get("gid"))
            
            response["mimamori_req"] = None if not mimamori_req else mimamori_req[0]

            LoggerService.log_info(f"=== Start step 7.1 update_mimamori_images === request_id: {request_id}")

            if response["mimamori_req"] and images_raw:
                LoggerService.log_info(f"=== Start step 7.1.1 update_mimamori_images === request_id: {request_id}")
                self.update_mimamori_images(response["mimamori_req"], images_raw, params.get("gid"))
                response["mimamori_req"] = self.mimamori_repository.getMimamoriRequest(params.get("gid"), response["mimamori_req"].get("id"))

            response["conversation"] = conversation

            # Step 8: Create conversation name if not exists
            LoggerService.log_info(f"=== Start step 8 create_conversation_name === request_id: {request_id}")
            conversation_name = conversation.get("name")
            if not conversation_name:
                conversation_name_result = ConversationNameAgent.run({
                        "conversation": messagesConservePayload
                    })
                LoggerService.log_info(f"=== Start step 8.1 run ConversationNameAgent === request_id: {request_id}")
                conversation_name = conversation_name_result[0].get("text") if conversation_name_result and conversation_name_result[0] else None

                LoggerService.log_info(f"=== Start step 8.2 update_conversation === request_id: {request_id}")
                self.conversation_repository.update_conversation(conversation.get("id"), params.get("gid"), {"name": conversation_name})
                
                response["conversation"] = self.getConversation({
                    "gid": params.get("gid"),
                    "conversation_id": conversation.get("id"),
                    "uid": params.get("uid")
                })

            response["status"] = "success"

            # Convert Decimal values to native Python types for JSON serialization
            response = Common.convert_decimals_to_native(response)
            self.ai_agent_mimamori_chat_subscription(response)

            LoggerService.log_info(f"=== Done Create mimamori request === request_id: {request_id}")

            return response

        except Exception as e:
            import traceback
            print("Error in MimamoriGenerator.run:", e)
            LoggerService.log_info( f"Error in MimamoriGenerator.run:: {str(e)}")
            traceback.print_exc()
            response["status"] = "error"
            response["messages"] = None
            response["error"] = str(e)
            return response
        
        finally:
            self.heartbeat.stop()

    def formatConversePayload(self, messagesConservePayload):
        messagesConservePayloadTemp = []
        contentConservePayload = []
        images = []
        for messageConservePayload in messagesConservePayload:
            for content in messageConservePayload["content"]:
                if "text" in content:
                    contentConservePayload = [{
                        "text": content['text'],
                    }]

                if "image" in content:
                    image = self.s3.detectImagesFromS3(content["image"])
                    if image:
                        images.append(content["image"])
                        contentConservePayload.append(image)
            
            messagesConservePayloadTemp.append({"role": messageConservePayload["role"], "content": contentConservePayload})
            contentConservePayload = []
        
        return (messagesConservePayloadTemp, images)
            

    def getConversation(self, params):
        """
        Retrieve an existing conversation by gid and conversation_id, or create a new one if not found.
        """
        if params.get("conversation_status", "") == "create":
            return self.conversation_repository.create_conversation(params)
        
        conversations = self.conversation_repository.get_conversation_by_gid(params.get("gid"))
        conversation_id = params.get("conversation_id")

        if conversations and conversation_id:
            conversation = next((c for c in conversations if c.get("id") == conversation_id), None)
            if conversation:
                return conversation

        # Create a new conversation if not found
        return self.conversation_repository.create_conversation(params)

    def addMessages(self, conversation, messages):
        return self.conversation_repository.add_messages(conversation.get("id"), messages)

    def addPromptEditSection(self, params):
        if not params.get("edit"):
            return params["message"]

        prompt = f"""
            Please infer the content to edit based on the request.
            You are only allowed to edit the section: {params.get('edit')}
            Absolutely DO NOT modify other sections.
            User request: \n
            {params.get("message")["content"][0]["text"] }
            Rules:
                - Update ONLY the specified section "{params.get('edit')}". Do not change other sections.
                - Keep other sections exactly the same.
            """
        
        params["message"]["content"][0]["text"] = prompt
        
        return params["message"]
    
    def update_mimamori_images(self, mimamori_req, images_raw, gid):
        images = images_raw + (mimamori_req.get("requirement", {}).get("images") or [])

        requirement = {
            **mimamori_req.get("requirement", {}),
            "images": images,
        }

        LoggerService.log_info(f"=== update_mimamori_images requirement ==={requirement}")

        updates = {
            "requirement": requirement,
        }

        self.mimamori_repository.update_mimamori_request({
            "gid": gid,
            "id": mimamori_req.get("id"),
        }, updates)

    def ai_agent_mimamori_chat_subscription(self, response):
        """
        Notify the AI agent about the assistant's response and return the response.
        """
        notify_ai_agent_mimamori_chat(
            conversation=response["conversation"],
            mimamori_req=response["mimamori_req"],
            status=response["status"],
            message=response["message"]
        )
        return response