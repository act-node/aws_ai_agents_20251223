import sys
import os
sys.path.append(os.path.dirname(__file__))

import json
import boto3
import uuid

RUNTIME_NAME = "bedrock_agent_service_runtime_" + os.getenv("APP_ENV")

agent_core_control = boto3.client("bedrock-agentcore-control", region_name="ap-northeast-1")
agent_core = boto3.client("bedrock-agentcore")

def handler(body):
    response = agent_core_control.list_agent_runtimes()
    runtime = next(
        (rt for rt in response.get("agentRuntimes", []) if rt["agentRuntimeName"] == RUNTIME_NAME),
        None
    )

    if runtime:
        runtime_arn = runtime["agentRuntimeArn"]

        print(runtime_arn)
        print(body)

        response = agent_core.invoke_agent_runtime(
            agentRuntimeArn=runtime_arn,

            payload=json.dumps(body),
            qualifier="DEFAULT",
        )

        response_body = response['response'].read()
        response_data = json.loads(response_body)

        return response_data

    else:
        return {
            "message": "Runtime not found.",
            "status": "failed"
        }