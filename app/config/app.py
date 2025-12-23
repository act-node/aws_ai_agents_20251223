# ===== mimamori_system/config.py =====
import os
from typing import Dict, Any

class AppConfig:
    # Bedrock設定
    BEDROCK_MODEL_ID = "anthropic.claude-3-5-sonnet-20241022-v2:0"
    BEDROCK_MAX_TOKENS = 4000
    BEDROCK_TEMPERATURE = 0.7
    BEDROCK_TOP_P = 0.9

    AWS_REGION = "ap-northeast-1"
    APP_ENV = os.getenv('APP_ENV', 'dev')
    MIMAMORI_LOG_GROUP = f"{APP_ENV}-mimamori-ai-agent"

    BEDROCK_MODEL_CLAUDE_SONNET = "apac.anthropic.claude-sonnet-4-20250514-v1:0"
    BEDROCK_MODEL_NOVA_PREMIER = "arn:aws:bedrock:us-east-1:920957371731:inference-profile/us.amazon.nova-premier-v1:0"
    BEDROCK_MODEL_NOVA_LITE = "amazon.nova-lite-v1:0"
    BEDROCK_MODEL_NOVA_PRO = "arn:aws:bedrock:ap-northeast-1:920957371731:inference-profile/apac.amazon.nova-pro-v1:0"

    ACT_NODE_AI_AGENT_CONVERSATION_BUCKET = f"act-node-ai-agent-conversations-{APP_ENV}"
    ACT_NODE_AI_IMAGE_BUCKET = f"act-node-ai-image-{APP_ENV}"
    ACT_NODE_IMAGE_BUCKET = f"act-node-image-{APP_ENV}"

    GROUP_RECORD_CATALOG_TABLE = f"{APP_ENV}_app_mstr_group-record-catalog"
    MIMAMORI_CONVERSATION_TABLE = f"{APP_ENV}_app_mstr_ai_mimamori_conversation"
    MIMAMORI_REQUEST_TABLE = f"{APP_ENV}_app_mstr_ai_mimamori_request"
    MIMAMORI_RESULT_TABLE = f"{APP_ENV}_mimamori_result"
    MIMAMORI_MESSAGES_TABLE = f"{APP_ENV}_app_mstr_ai_mimamori_message"
    COM_MSTR_GROUP_MEMBER_TABLE = f"{APP_ENV}_com_mstr_group-member"
    APP_MSTR_GROUP_AI_CAM_TABLE = f"{APP_ENV}_app_mstr_group-ai-cam"
    
    @classmethod
    def get_inference_config(cls) -> Dict[str, Any]:
        """推論設定を取得"""
        return {
            'maxTokens': cls.BEDROCK_MAX_TOKENS,
            'temperature': cls.BEDROCK_TEMPERATURE,
            'topP': cls.BEDROCK_TOP_P
        }
    
    @classmethod
    def get_appsync_graphql_endpoint(cls) -> str:
        """AppSync GraphQLエンドポイントを取得"""
        if os.getenv('APP_ENV', '') == 'dev':
            return "https://2cx2r56qhvhgfpc6uj42bxrtiy.appsync-api.ap-northeast-1.amazonaws.com/graphql"
        elif os.getenv('APP_ENV', '') == 'stg':
            return "https://4eygmfnibbf67dx622toom6mai.appsync-api.ap-northeast-1.amazonaws.com/graphql"
        elif os.getenv('APP_ENV', '') == 'prod':
            return "https://kihy3dpxcvbhhhq3rf3553iwm4.appsync-api.ap-northeast-1.amazonaws.com/graphql"
            
    @staticmethod
    def getNovaPremierModelId() -> str:
        """NovaモデルIDを取得"""
        if os.getenv('APP_ENV', '') == 'dev':
            return "arn:aws:bedrock:us-east-1:920957371731:inference-profile/us.amazon.nova-premier-v1:0"
        elif os.getenv('APP_ENV', '') == 'stg':
            return "arn:aws:bedrock:us-east-1:920957371731:inference-profile/us.amazon.nova-premier-v1:0"
        elif os.getenv('APP_ENV', '') == 'prod':
            return "arn:aws:bedrock:us-east-1:384611478112:inference-profile/us.amazon.nova-premier-v1:0"
