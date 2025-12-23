"""エージェントのユニットテスト"""
import pytest
from agent.agent import agent, calculate

def test_calculate_tool():
    """計算ツールのテスト"""
    result = calculate("2 + 2")
    assert "4" in result

def test_calculate_error():
    """計算エラーのテスト"""
    result = calculate("invalid")
    assert "エラー" in result

@pytest.mark.asyncio
async def test_agent_basic_response():
    """エージェントの基本応答テスト"""
    result = agent("こんにちは")
    assert result.message is not None
    assert len(result.message) > 0

def test_invoke_with_valid_payload():
    """有効なペイロードでの呼び出しテスト"""
    from agent.agent import invoke
    
    payload = {"prompt": "テストメッセージ"}
    result = invoke(payload)
    
    assert "result" in result or "error" in result

def test_invoke_with_empty_payload():
    """空のペイロードでの呼び出しテスト"""
    from agent.agent import invoke
    
    payload = {}
    result = invoke(payload)
    
    assert "error" in result