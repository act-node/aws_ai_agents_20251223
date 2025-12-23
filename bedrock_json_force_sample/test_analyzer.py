#!/usr/bin/env python3
"""
日本語分析システムのテスト用スクリプト
AWS認証情報が設定されている必要があります
"""

from japanese_analyzer import JapaneseAnalyzer
import json

def test_single_input():
    """
    単一のテキスト入力をテストする
    """
    analyzer = JapaneseAnalyzer()
    
    # ユーザーからの入力例
    test_input = "こんにちは！"
    
    print("=== 日本語発話分析システム ===")
    print(f"入力: {test_input}")
    print("\n分析結果:")
    print("-" * 50)
    
    try:
        result = analyzer.analyze_japanese_format(test_input)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return True
    except Exception as e:
        print(f"エラーが発生しました: {e}")
        return False

def test_interactive():
    """
    インタラクティブなテスト
    """
    analyzer = JapaneseAnalyzer()
    
    print("\n=== インタラクティブモード ===")
    print("分析したい日本語を入力してください（'quit'で終了）:")
    
    while True:
        user_input = input("\n> ")
        
        if user_input.lower() == 'quit':
            break
            
        if not user_input.strip():
            continue
            
        print(f"\n分析結果 (入力: {user_input}):")
        print("-" * 50)
        
        try:
            result = analyzer.analyze_japanese_format(user_input)
            print(json.dumps(result, ensure_ascii=False, indent=2))
        except Exception as e:
            print(f"エラーが発生しました: {e}")

def main():
    """
    メイン関数
    """
    print("AWS Bedrock日本語分析システムのテストを開始します")
    print("注意: AWS認証情報が正しく設定されている必要があります")
    
    # 単一テスト
    success = test_single_input()
    
    if success:
        # インタラクティブテスト
        test_interactive()
    else:
        print("\n基本テストが失敗しました。AWS認証情報を確認してください。")

if __name__ == "__main__":
    main()