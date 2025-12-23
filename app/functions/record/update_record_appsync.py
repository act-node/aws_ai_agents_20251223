from app.utils import AppSyncClient
from app.functions import Authorization, Response
import json
from datetime import datetime, timedelta, timezone


def run(payload):
    """
    Update a record in AppSync (sync)
    """
    appsync_params = payload.get("appsync_params") or {}
    gid = appsync_params.get("gid") or payload.get("gid")
    uid = appsync_params.get("uid") or payload.get("uid")

    # # Validate group membership
    if not Authorization.is_user_in_group({"gid": gid, "uid": uid}):
        return Response.create_error_response(401, "Unauthorized")

    # Defaults for time values
    now = datetime.now(timezone.utc)
    now_str = now.isoformat(timespec='milliseconds').replace('+00:00', 'Z')
    default_time_e = (now + timedelta(seconds=60)).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
    id = payload.get("record_id")
    time_s = appsync_params.get("time_s", now_str)
    time_e = appsync_params.get("time_e", default_time_e)
    time_d = appsync_params.get("time_d", 60)
    state = appsync_params.get("state", "end")
    activity = appsync_params.get("activity", {})
    place = appsync_params.get("place", [])
    record_item = appsync_params.get("record_item", [])
    memo = appsync_params.get("memo", {})
    images = appsync_params.get("images", [])

    appsync_client = AppSyncClient(auth_mode="IAM")

    gql_operator_record_update_lambda = {
        "query": """
            mutation recordUpdateLambda(
                $gid: String!,
                $id: String!,
                $time_s: String,
                $time_e: String,
                $time_d: Int,
                $state: String,
                $memo: MemoInput,
                $images: [ImageInput],
                $activity: RecordItemInput,
                $place: [RecordItemInput],
                $record_item: [RecordItemInput],
                $dashboard_trigger: [String]
            ){
                recordUpdateLambda(
                    gid: $gid,
                    id: $id,
                    time_s: $time_s,
                    time_e: $time_e,
                    time_d: $time_d,
                    state: $state,
                    memo: $memo,
                    images: $images,
                    activity: $activity,
                    place: $place,
                    record_item: $record_item,
                    dashboard_trigger: $dashboard_trigger
                ){
                    gid,
                    id,
                    time_s,
                    time_e,
                    time_d,
                    state,
                    activity {
                        id, cid, c_code, c_name, name, name_b, value, unit, record_panel,
                        record_data { name, value, value_string, values, unit, c_code, cid },
                        unit_price, currency, icon, color, history
                    },
                    place {
                        id, cid, c_code, c_name, name, name_b, value, unit, record_panel,
                        record_data { name, value, value_string, values, unit, c_code, cid },
                        unit_price, currency, icon, color, history
                    },
                    record_item {
                        type, id, cid, c_code, c_name, name, name_b, value, unit, record_panel,
                        record_data { name, value, value_string, values, unit, c_code, cid },
                        unit_price, currency, icon, color, history
                    },
                    memo { text, state },
                    images { name, key, identityId, type, size, state, thumbnailKey, thumbnailSize, thumbnailState },
                    history_update {
                        gid, place_id,
                        history {
                            id, apply_date,
                            record {
                                type, id, cid, c_code, c_name, name, name_b, value, unit, record_panel,
                                record_data { name, value, value_string, values, unit, c_code, cid },
                                unit_price, currency, icon, color, history
                            }
                        },
                        reg_uid, reg_date, update_uid, update_date
                    },
                    reg_uid, reg_date, update_uid, update_date
                }
            }
        """
    }

    variables = {
        "gid": gid,
        "id": id,
        "time_s": time_s,
        "time_e": time_e,
        "time_d": time_d,
        "state": state,
        "activity": activity,
        "place": place,
        "record_item": record_item,
        "memo": memo,
        "images": images,
        # "dashboard_trigger": appsync_params.get("dashboard_trigger")  # thêm nếu cần
    }

    # print('7. 記録データの書込み（Appsync経由） record_data', json.dumps(variables, ensure_ascii=True))

    try:
        res = appsync_client.mutation(
            mutation=gql_operator_record_update_lambda["query"],
            variables=variables,
            operation_name="recordUpdateLambda"
        )

        if res["data"] and res["data"]["recordUpdateLambda"]:
            return res["data"]["recordUpdateLambda"]
    except Exception as error:
        print("createNewRecord--error----------", json.dumps({"error": str(error)}, ensure_ascii=True))
        return Response.create_error_response(500, "AppSync mutation failed")
