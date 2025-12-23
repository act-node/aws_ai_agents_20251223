from app.utils import AppSyncClient
from app.functions import Authorization, Response
import json

def run(payload):
    """
    Update a record in AppSync (sync)
    """
    appsync_params = payload.get("appsync_params") or {}
    gid = appsync_params.get("gid") or payload.get("gid")
    uid = appsync_params.get("uid") or payload.get("uid")

    # Validate required identifiers early
    if not gid or not uid:
        return Response.create_error_response(400, "Missing gid or uid")

    # Validate group membership
    if not Authorization.is_user_in_group({"gid": gid, "uid": uid}):
        return Response.create_error_response(401, "Unauthorized")

    # Params
    catalog_type = appsync_params.get("type") or payload.get("type") or "state"
    page_num = appsync_params.get("page_num") or payload.get("page_num") or 1
    page_size = appsync_params.get("page_size") or payload.get("page_size") or 500
    c_code = appsync_params.get("c_code") or payload.get("c_code")
    cid = appsync_params.get("cid") or payload.get("cid")
    search_key = appsync_params.get("search_key") or payload.get("search_key")
    order_by = appsync_params.get("order_by") or payload.get("order_by")

    appsync_client = AppSyncClient(auth_mode="IAM")

    gql_query_web_catalog = {
        "query": """
            query queryWebCatalog($uid: String!, $gid: String!, $type: String!, $page_num: Int, $page_size: Int, $c_code: String, $cid: String, $search_key: String, $order_by: QueryOrderByInput) {
                queryWebCatalog(
                    uid: $uid
                    gid: $gid
                    type: $type
                    c_code: $c_code
                    cid: $cid
                    page_num: $page_num
                    page_size: $page_size
                    search_key: $search_key
                    order_by: $order_by
                ) {
                    catalogs {
                        type
                        cid
                        c_code
                        c_name { jp en }
                        name { jp en }
                        explain
                        info { source code_in_source shape cavoc_uri }
                        value
                        unit
                        record_panel
                        record_data { name value unit values value_string c_code cid }
                        icon
                        color
                        region
                        farm_type
                    }
                    total_record
                    total_page
                }
            }
        """
    }

    variables = {
        "gid": gid,
        "uid": uid,
        "type": catalog_type,
        "page_num": page_num,
        "page_size": page_size,
    }
    if c_code is not None:
        variables["c_code"] = c_code
    if cid is not None:
        variables["cid"] = cid
    if search_key is not None:
        variables["search_key"] = search_key
    if order_by is not None:
        variables["order_by"] = order_by

    print("variables", variables)

    try:
        response = appsync_client.query(
            query=gql_query_web_catalog["query"],
            variables=variables,
            operation_name="queryWebCatalog"
        )
        resp_data = (response or {}).get("data", {})
        result = resp_data.get("queryWebCatalog", {})

        return {
            "catalogs": result.get("catalogs", []),
            "total_record": result.get("total_record", 0),
            "total_page": result.get("total_page", 0),
        }
    except Exception as e:
        # Ensure ASCII-safe logging to avoid charmap errors
        try:
            print("get_web_catalog--error----------", json.dumps({"error": str(e)}, ensure_ascii=True))
        except Exception:
            print("get_web_catalog--error----------", f"error={type(e).__name__}")
        return {"catalogs": [], "total_record": 0, "total_page": 0}
