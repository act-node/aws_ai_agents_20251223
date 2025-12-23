from app.functions import Authorization
from app.functions import Response
from app.repostories import MimamoriRepository

def run(payload):
    print("Start create_mimamori_request")
    if not Authorization.is_user_in_group(payload.get("params")):
        return Response.create_error_response(401, "Unauthorized")

    print("Authorization passed")

    mimamori_request = MimamoriRepository().createOrUpdateMimamoriRequest(
        payload.get("args"), 
        payload.get("params")
    )


    return Response.create_success_response(
        {
            "mimamori_request": mimamori_request
        }
    )