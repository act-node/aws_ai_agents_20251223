import boto3

# Configuration
REGION = "ap-northeast-1"
SERVICE = "bedrock-agent-service"
STATE = "prod"
STACK_NAME = f"{SERVICE}-{STATE}"
RUNTIME_NAME = f'{SERVICE.replace("-", "_")}_runtime_{STATE}'

# Create clients
cf = boto3.client("cloudformation", region_name=REGION)
client = boto3.client("bedrock-agentcore-control", region_name=REGION)

# Get outputs from CloudFormation
response = cf.describe_stacks(StackName=STACK_NAME)
outputs = response["Stacks"][0]["Outputs"]

ecr_uri = next(
    (o["OutputValue"] for o in outputs if o["OutputKey"] == "ECRRepositoryUri"),
    None
)
role_arn = next(
    (o["OutputValue"] for o in outputs if o["OutputKey"] == "AgentCoreRuntimeRoleArn"),
    None
)

print(f"ECR URI: {ecr_uri}")
print(f"Role ARN: {role_arn}")

# 🧩 Check if runtime already exists
existing = client.list_agent_runtimes()

runtime_exists = any(
    rt["agentRuntimeName"] == RUNTIME_NAME for rt in existing.get("agentRuntimes", [])
)

if runtime_exists:
    print(f"⚠️ Runtime '{RUNTIME_NAME}' already exists, skipping creation.")
else:
    print(f"🧱 Runtime '{RUNTIME_NAME}' not found, creating new...")
    response = client.create_agent_runtime(
        agentRuntimeName=RUNTIME_NAME,
        agentRuntimeArtifact={
            "containerConfiguration": {"containerUri": f"{ecr_uri}:latest"}
        },
        networkConfiguration={"networkMode": "PUBLIC"},
        roleArn=role_arn,
    )

    print("✅ Agent Runtime created successfully!")
    print(f"Agent Runtime ARN: {response['agentRuntimeArn']}")
    print(f"Status: {response['status']}")
