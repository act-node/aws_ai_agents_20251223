import os
from app.utils.appsync import AppSyncClient
from app.utils import LoggerService


def run(mimamori_req: dict, message: dict, status: str | None = None, conversation: dict | None = None):
    mutation = (
        """
        mutation aiAgentMimamoriChatNotify(
          $mimamori_req: MimamoriRequestInput,
          $message: MimamoriMessageInput!,
          $status: String,
          $conversation: MimamoriConversationInput!,
          $conversation_id: String

        ){
          aiAgentMimamoriChatNotify(
            mimamori_req: $mimamori_req,
            message: $message,
            status: $status,
            conversation: $conversation,
            conversation_id: $conversation_id
          ){
           mimamori_req{
                id
                conversation_id
                status
                collect_status
                requirement {
                    title,
                    monitoring_target,
                    alert{
                        description
                    }
                    cameras{
                        display_name,
                        ai_cam_id
                    },
                    data_record{
                        name,
                        description
                    },
                    notification_settings{
                        method,
                        level
                    },
                    images
                },
                created_at
            },
            message{
                role,
                content{
                    text,
                    image
                }
            },
            status,
            conversation{
                gid,
                uid,
                id,
                name
            },
            conversation_id
            
          }
        }
        """
    )

    mimamori_request = None
    if mimamori_req:
        mimamori_request = {
            "id": mimamori_req.get("id"),
            "conversation_id":  mimamori_req.get("conversation_id"),
            "status": mimamori_req.get("status"),
            "collect_status": mimamori_req.get("collect_status"),
            "created_at": mimamori_req.get("created_at"),
            "requirement": mimamori_req.get("requirement"),
        }

    variables = {
        "mimamori_req": mimamori_request,
        "message": message,
        "status": status,
        "conversation": conversation,
        "conversation_id": mimamori_req and mimamori_req.get("conversation_id"),
    }

    print("Sub", variables)
    LoggerService.log_info(msg=f"=== Start aiAgentMimamoriChatNotify: {variables}")
    client = AppSyncClient(auth_mode=os.getenv("APPSYNC_AUTH_MODE", "IAM"))
    return client.mutation(mutation=mutation, variables=variables, operation_name="aiAgentMimamoriChatNotify")
