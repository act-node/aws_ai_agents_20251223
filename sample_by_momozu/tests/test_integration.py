"""統合テスト"""
import pytest
import httpx

@pytest.mark.integration
@pytest.mark.asyncio
async def test_health_check():
    """ヘルスチェックエンドポイントのテスト"""
    # ローカルサーバーが起動している前提
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get("http://localhost:8080/ping")
            assert response.status_code == 200
        except httpx.ConnectError:
            pytest.skip("ローカルサーバーが起動していません")

@pytest.mark.integration
@pytest.mark.asyncio
async def test_invocation_endpoint():
    """呼び出しエンドポイントのテスト"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                "http://localhost:8080/invocations",
                json={"prompt": "テスト"}
            )
            assert response.status_code == 200
            data = response.json()
            assert "result" in data or "error" in data
        except httpx.ConnectError:
            pytest.skip("ローカルサーバーが起動していません")