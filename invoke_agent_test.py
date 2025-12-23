import boto3
import json
import traceback

try:
    print("Starting agent invocation...")
    
    agent_core_client = boto3.client('bedrock-agentcore')
    print("✅ Bedrock Agent Core client created")
    
    payload = json.dumps({
         "gid": "3fb70b6f-247e-4c33-840f-0c0eb21e9952",
         "uid": "3fb70b6f-247e-4c33-840f-0c0eb21e9953",
         "message": {
            "role": "user",
             "content": [
                {
                    "text": "Hãy giám sát cây này nhe"
                }
             ]
         }
    })
    print("✅ Payload prepared:", payload)

    print("Invoking agent runtime...")
    response = agent_core_client.invoke_agent_runtime(
        agentRuntimeArn='arn:aws:bedrock-agentcore:ap-northeast-1:920957371731:runtime/bedrock_agent_service_runtime_dev-AZXyUUBVOs',
        payload=payload,
        qualifier="DEFAULT"
    )
    print("✅ Agent runtime invoked successfully")

    response_body = response['response'].read()
    print("✅ Response body read, length:", len(response_body))
    
    response_data = json.loads(response_body)
    print("Agent Response:", json.dumps(response_data, indent=2, ensure_ascii=False))
    
except Exception as e:
    print("❌ Error occurred:")
    print(f"Error type: {type(e).__name__}")
    print(f"Error message: {str(e)}")
    print("Full traceback:")
    traceback.print_exc()