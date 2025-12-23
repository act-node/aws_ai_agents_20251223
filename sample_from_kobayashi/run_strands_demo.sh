#!/bin/bash

# Strands 実装のデモ実行スクリプト

echo "🚀 Mimamori Strands Implementation Demo"
echo "=========================================="
echo ""

# 仮想環境の確認
if [ ! -d ".venv" ]; then
    echo "⚠️  仮想環境が見つかりません。セットアップを実行します..."
    uv venv
    uv pip install strands-agents boto3
fi

# AWS認証情報の確認
if [ -z "$AWS_ACCESS_KEY_ID" ]; then
    echo "⚠️  AWS認証情報が設定されていません"
    echo "   AWS CLI で設定済みの場合は無視してください"
    echo ""
fi

echo "実行モードを選択してください:"
echo "1) 対話型セッション（CLI）"
echo "2) プログラマティック使用例"
echo ""
read -p "選択 (1/2): " choice

case $choice in
    1)
        echo "対話型セッションを開始します..."
        echo "（終了するには 'x' を入力）"
        echo ""
        uv run python mimamori_strands_implementation.py
        ;;
    2)
        echo "プログラマティック使用例を実行します..."
        echo ""
        uv run python mimamori_strands_implementation.py example
        ;;
    *)
        echo "無効な選択です"
        exit 1
        ;;
esac
