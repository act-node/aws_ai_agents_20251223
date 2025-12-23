#!/bin/bash

# セッションをリセットするスクリプト

echo "🗑️  セッションリセットツール"
echo "================================"
echo ""

if [ -d "./sessions" ]; then
    session_count=$(ls -1 ./sessions | wc -l | tr -d ' ')
    echo "既存のセッション: ${session_count}個"
    echo ""

    if [ "$session_count" -eq 0 ]; then
        echo "リセットするセッションがありません。"
        exit 0
    fi

    echo "オプションを選択してください:"
    echo "  1) 全てのセッションを削除"
    echo "  2) 特定のセッションを削除"
    echo "  3) キャンセル"
    echo ""
    read -p "選択 (1-3): " choice

    case $choice in
        1)
            echo ""
            read -p "本当に全てのセッションを削除しますか？ (yes/no): " confirm
            if [ "$confirm" = "yes" ]; then
                rm -rf ./sessions/*
                echo "✓ 全てのセッションを削除しました"
            else
                echo "キャンセルしました"
            fi
            ;;
        2)
            echo ""
            echo "既存のセッション:"
            i=1
            for session in ./sessions/*; do
                if [ -d "$session" ]; then
                    echo "  $i) $(basename $session)"
                    i=$((i+1))
                fi
            done
            echo ""
            read -p "削除するセッション番号: " sess_num

            # 配列にセッションを格納
            sessions=(./sessions/*)
            sess_idx=$((sess_num-1))

            if [ $sess_idx -ge 0 ] && [ $sess_idx -lt ${#sessions[@]} ]; then
                target="${sessions[$sess_idx]}"
                echo ""
                read -p "$(basename $target) を削除しますか？ (yes/no): " confirm
                if [ "$confirm" = "yes" ]; then
                    rm -rf "$target"
                    echo "✓ セッションを削除しました"
                else
                    echo "キャンセルしました"
                fi
            else
                echo "無効な番号です"
            fi
            ;;
        3)
            echo "キャンセルしました"
            ;;
        *)
            echo "無効な選択です"
            ;;
    esac
else
    echo "sessions ディレクトリが存在しません"
fi
