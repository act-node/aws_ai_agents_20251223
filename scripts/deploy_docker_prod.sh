#!/bin/bash
set -e
STAGE="prod"

SERVICE="bedrock-agent-service"
REGION="ap-northeast-1"
STACK_NAME="$SERVICE-$STAGE"
# 1️⃣ Get ECR URI from CloudFormation
ECR_URI=$(aws cloudformation describe-stacks \
  --stack-name $STACK_NAME \
  --region $REGION \
  --query "Stacks[0].Outputs[?OutputKey=='ECRRepositoryUri'].OutputValue" \
  --output text)

if [ -z "$ECR_URI" ]; then
  echo "❌ ECRRepositoryUri not found, please run 'sls deploy' first."
  exit 1
fi

echo "✅ ECR URI: $ECR_URI"

# 2️⃣ Build & Push Docker image
echo "✅ Start login to ECR..."
aws ecr get-login-password --region $REGION | docker login --username AWS --password-stdin $ECR_URI
echo "✅ Start building Docker image..."
docker buildx build --platform linux/arm64 -t $SERVICE:arm64 --build-arg APP_ENV=$STAGE --build-arg BUILD_TIME=$(date +%s)  --load .
echo "✅ Tag Docker image..."
docker tag $SERVICE:arm64 $ECR_URI:latest
echo "✅ Push Docker image..."
docker push $ECR_URI:latest
echo "✅ Docker image pushed!"