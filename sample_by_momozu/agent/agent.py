"""Strands Agent実装"""
from typing import Dict, Any, AsyncIterator
from strands import Agent, tool
from bedrock_agentcore.runtime import BedrockAgentCoreApp
import logging

# ロギング設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# カスタムツールの定義
@tool
def calculate(expression: str) -> str:
    """
    数式を計算します。
    
    Args:
        expression: 計算する数式（例: "2 + 2"）
    
    Returns:
        計算結果
    """
    try:
        result = eval(expression, {"__builtins__": {}}, {})
        return f"計算結果: {result}"
    except Exception as e:
        return f"計算エラー: {str(e)}"

# Strandsエージェントの初期化
agent = Agent(
    tools=[calculate],
    system_prompt="あなたは親切なAIアシスタントです。質問に丁寧に答えてください。"
)

# AgentCoreアプリケーションの初期化
app = BedrockAgentCoreApp()

@app.entrypoint
def invoke(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    同期エージェント呼び出し
    
    Args:
        payload: 入力ペイロード
    
    Returns:
        エージェントの応答
    """
    try:
        user_message = payload.get("prompt", "")
        if not user_message:
            logger.warning("プロンプトが空です")
            return {"error": "プロンプトが必要です"}
        
        logger.info(f"Processing message: {user_message[:50]}...")
        result = agent(user_message)
        
        return {
            "result": result.message,
            "status": "success"
        }
    except Exception as e:
        logger.error(f"Error processing request: {str(e)}")
        return {
            "error": str(e),
            "status": "error"
        }

@app.entrypoint
async def invoke_stream(payload: Dict[str, Any]) -> AsyncIterator[Dict[str, Any]]:
    """
    ストリーミングエージェント呼び出し
    
    Args:
        payload: 入力ペイロード
    
    Yields:
        エージェントのストリーミング応答
    """
    try:
        user_message = payload.get("prompt", "")
        if not user_message:
            yield {"error": "プロンプトが必要です"}
            return
        
        logger.info(f"Streaming message: {user_message[:50]}...")
        stream = agent.stream_async(user_message)
        
        async for event in stream:
            yield event
            
    except Exception as e:
        logger.error(f"Error in streaming: {str(e)}")
        yield {"error": str(e)}

if __name__ == "__main__":
    app.run()