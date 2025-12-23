from app.functions import Authorization
from app.functions import Response
from app.repostories import ConversationRepository

def run(payload):
    if not Authorization.is_user_in_group(payload):
        return Response.create_error_response(401, "Unauthorized")

    ConversationRepository().update_conversation(
        payload.get("conversation_id"), 
        payload.get("gid"), 
        payload.get("data")
    )

    return Response.create_success_response({"message": "Conversation updated successfully"})