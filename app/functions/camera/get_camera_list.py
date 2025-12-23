from app.utils import DynamoDBClient
from app.functions.auth import Authorization
from app.config import AppConfig
from app.functions.response import Response

def run(payload):
    print("payload camera get_camera_list ==> ", payload)
    # Validate authorization
    if not Authorization.is_user_in_group(payload):
        return Response.create_error_response(401, "Unauthorized")
    
    # Get cameras for group
    gid = payload.get("gid")
    cameras = get_cameras_for_group(gid)

    print("cameras run l==> ", len(cameras))

    return Response.create_success_response({"camera_list": cameras})

def get_cameras_for_group(gid):
    """Get list of cameras for a specific group ID"""
    db = DynamoDBClient()
    try:
        response = db.query(
            AppConfig.APP_MSTR_GROUP_AI_CAM_TABLE,
            {"gid": gid}
        )
    except Exception as e:
        return Response.create_error_response(500, "Internal Server Error")
    
    return [format_camera(item) for item in response if item.get("status") == "Connected" and item.get("record_status") == "Recording" ]

def format_camera(camera_item):
    """Format camera item for response"""
    return {
        "ai_cam_id": camera_item.get("ai_cam_id"),
        "display_name": camera_item.get("name") + " - (" + camera_item.get("record", {}).get("place", [])[0].get("name") + ")",
        "name": camera_item.get("name"),
        "place_name": camera_item.get("record", {}).get("place", [])[0].get("name"),
        "gid": camera_item.get("gid"),
        "key": camera_item.get("key"),
    }
