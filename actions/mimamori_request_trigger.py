import json
from typing import ItemsView
from urllib.parse import unquote_plus
from actions import invoke_agent
import boto3
from boto3.dynamodb.conditions import Key
import os

db = None
APP_ENV = os.getenv('ENV_STATE', 'dev')
MIMAMORI_REQUEST_TABLE = f"{APP_ENV}_app_mstr_ai_mimamori_request"
GROUP_AI_CAM_TABLE = f"{APP_ENV}_app_mstr_group-ai-cam"
AWS_REGION = os.getenv('APPSYNC_REGION', 'ap-northeast-1')

def extract_group_and_key(s3_key):
    k = unquote_plus(s3_key or "")
    parts = [p for p in k.split("/") if p]
    g = parts[0] if len(parts) > 0 else None
    k1 = parts[1] if len(parts) > 1 else None
    d = parts[2] if len(parts) > 2 else None
    img = parts[3] if len(parts) > 3 else None
    fn = parts[4] if len(parts) > 4 else None
    return g, k1, d, img, fn
    
def get_active_mimamori(db, table, gid):
    if not gid:
        return []
    try:
        tbl = db.Table(table)
        resp = tbl.query(
            IndexName="gid-status-index",
            KeyConditionExpression=Key("gid").eq(gid) & Key("status").eq("active")
        )
        return resp.get("Items", [])
    except Exception as e:
        print("mimamori query error:", str(e))
        return []

def match_requests_by_cam(active_requests, ai_cam_id):
    if not ai_cam_id:
        return []
    res = []

    print("active_requests ==> ", active_requests)
    print("ai_cam_id ==> ", ai_cam_id)

    for item in active_requests:
        cams = ((item.get("requirement") or {}).get("cameras")) or []
        ids = [c.get("ai_cam_id") for c in cams if isinstance(c, dict)]
        if ai_cam_id in ids:
            res.append({
                "id": item.get("id"), 
                "conversation_id": item.get("conversation_id"),
                "uid": item.get("uid") or None,
                })
    return res

def get_ai_cam_index(db, table, index_name, key):
    try:
        tbl = db.Table(table)
        resp = tbl.query(
            IndexName=index_name,
            KeyConditionExpression=Key("group_code").eq(key.get("group_code")) & Key("key").eq(key.get("key"))
        )

        items = resp.get("Items", [])
        print("resp ==> ", items)
        return items
    except Exception as e:
        print(f"query_index {index_name} error:", str(e))
        return []

def handler(event, context):
    print("APP_ENV ==> ", APP_ENV)
    response = {
        "status": "faild", 
        "count": 0, 
        "results": [],
    }

    body = event.get("body", [])
    if isinstance(body, str):
        body = json.loads(body)
    elif not body:
        body = event

    print("body after ==> ", body)
    records = body["Records"]
    results = []

    if records and len(records) > 0:
        msg = records[0]
        raw_json = msg["body"]
        data = json.loads(raw_json)
        print("data", data)

    results = []
    record = data["Records"][0]

    print("record ==> ", record)

    global db
    if db is None:
        db = boto3.resource("dynamodb", region_name=AWS_REGION)
    if not record:
        return response

    try:
        print("record", record )

        s3 = record.get("s3") or {}
        key = ((s3.get("object") or {}).get("key"))
        group_code, cam_key, date, images_file, file_name = extract_group_and_key(key)
        cam = None
        print("group_code",group_code)
        print("cam_key", cam_key)
        print("GROUP_AI_CAM_TABLE", GROUP_AI_CAM_TABLE)
        print("date", date)
        print("images_file", images_file)
        print("file_name", file_name)

        if not date or not images_file or not file_name:
            print("Invalid key format")
            return response

        if group_code and cam_key:
            try:
                items = get_ai_cam_index(db, GROUP_AI_CAM_TABLE, "group_code-key-index", {"group_code": group_code, "key": cam_key})
                cam = items[0] if items else None
            except Exception as e:
                print("getAiCamIndex error:", str(e))
        active_requests = []
        matched_requests = []

        print("cam ==> ", cam)

        if not cam:
            print("Cam not found")
            return 

        gid = cam.get("gid")
        ai_cam_id = cam.get("ai_cam_id")
        active_requests = get_active_mimamori(db, MIMAMORI_REQUEST_TABLE, gid)
        matched_requests = match_requests_by_cam(active_requests, ai_cam_id)
        print("matched_requests", matched_requests)

        for mimamori_req in matched_requests:
            param = {
                "gid": gid,
                "ai_cam_id": ai_cam_id,
                "task_id": mimamori_req.get("id"),
                "uid": mimamori_req.get("uid"),
                "key_s3": key,
                "type": "mimamori_analyse"
            }
            print("param ==> ", param)
            response = invoke_agent(param)
            print("response ==> ", response)
        
        response["status"] = "ok"

        return response

    except Exception as e:
        print("record error:", str(e))
    return {"status": "ok", "count": 1, "results": results}
