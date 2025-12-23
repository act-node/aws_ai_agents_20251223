from app.functions import Authorization
from app.functions import Response
from app.utils import DynamoDBClient
from app.config import AppConfig

def run(payload):
    if not Authorization.is_user_in_group(payload):
        return Response.create_error_response(401, "Unauthorized")

    resp_items = DynamoDBClient().query_index(
        table_name=AppConfig.GROUP_RECORD_CATALOG_TABLE,
        index_name="gid-type-index",
        key_condition={
            "gid": payload.get("gid"),
            "type": "state"
        }
    )
    
    print("resp", len(resp_items))

    return resp_items


