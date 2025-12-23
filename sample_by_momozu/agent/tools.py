"""カスタムツール定義"""
from strands import tool
import requests
from typing import Optional

@tool
def search_web(query: str) -> str:
    """
    Web検索を実行します（モック実装）
    
    Args:
        query: 検索クエリ
    
    Returns:
        検索結果
    """
    # 実際の実装ではAPIを呼び出す
    return f"'{query}' の検索結果（モック）"

@tool
def get_weather(city: str) -> str:
    """
    指定された都市の天気を取得します（モック実装）
    
    Args:
        city: 都市名
    
    Returns:
        天気情報
    """
    # 実際の実装では天気APIを呼び出す
    return f"{city}の天気: 晴れ、気温25度（モック）"