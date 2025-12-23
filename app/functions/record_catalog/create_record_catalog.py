from app.functions import Authorization
from app.functions import Response
from app.utils import DynamoDBClient

def run(payload):
    if not Authorization.is_user_in_group(payload):
        return Response.create_error_response(401, "Unauthorized")
        
    table = payload.get("table_name", "")
    item = payload.get("item", {})

    if not table or not item:
        return Response.create_error_response(400, "Missing table_name or item")

    db = DynamoDBClient()
    resp = db.put_item(
        table_name=table,
        item=item
    )

    return resp
