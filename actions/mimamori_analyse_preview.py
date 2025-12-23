import sys
import os
sys.path.append(os.path.dirname(__file__))

import json
from actions import invoke_agent

def handler(event, context):
    body = event.get("body")
    if isinstance(body, str):
        body = json.loads(body)
    elif not body:
        body = event

    body["type"] = "mimamori_analyse_preview"
    print("body ==> ", body)
    response = invoke_agent(body)
    print("response ==> ", response)

    return response