from app.utils import DynamoDBClient
from app.config import AppConfig

class Authorization:
    @staticmethod
    def is_user_in_group(payload) -> bool:
        uid = payload.get("uid")
        gid = payload.get("gid")

        dynamodb_client = DynamoDBClient()
        response = dynamodb_client.get_item(
            AppConfig.COM_MSTR_GROUP_MEMBER_TABLE,
            {
                "gid": gid,
                "uid": uid
            }
        )

        if response and int(response.get("auth_code", 0)) >= 30:
            return True
        
        return False