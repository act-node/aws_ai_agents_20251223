import os
from app.utils.appsync import AppSyncClient
from app.utils import LoggerService


def run(conversation_id: str, role: str, content: list, time_s: str | None = None, updated_at: str | None = None):
    mutation = (
        """
        mutation aiAgentCamTestNotify(
          $conversation_id: String!,
          $role: String!,
          $content: [InputContent]!,
          $time_s: String,
          $updated_at: String
        ){
          aiAgentCamTestNotify(
            conversation_id: $conversation_id,
            role: $role,
            content: $content,
            time_s: $time_s,
            updated_at: $updated_at
          ){
            conversation_id
            task_id
            time_s
            message {
              role
              content {
                image
                text
              } 
            }
          }
        }
        """
    )
    variables = {
        "conversation_id": conversation_id,
        "role": role,
        "content": content,
        "time_s": time_s,
        "updated_at": updated_at,
    }

    print("Sub", variables)
    LoggerService.log_info(msg=f"=== Start TestSubscription: {variables}")
    client = AppSyncClient(auth_mode=os.getenv("APPSYNC_AUTH_MODE", "IAM"))
    return client.mutation(mutation=mutation, variables=variables, operation_name="aiAgentCamTestNotify")