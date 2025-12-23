# Mimamori Strands Agent

[Strands Agents](https://github.com/strands-ai/strands) フレームワークを使用したAI駆動の監視リクエスト設定エージェント

[English](README.md) | 日本語

## 概要

このプロジェクトは、自然な対話を通じてユーザーが監視システムを構成できる対話型エージェントを実装しています。エージェントは段階的に要件を収集し、構造化された監視設定（MCP Request JSON）を生成します。

**主な特徴:**
- 🤖 **対話型インターフェース** - 複雑な設定を自然言語で対話
- 🔧 **7つの専門ツール** - 段階的なデータ収集のためのモジュラーツール
- 💾 **セッション管理** - いつでも会話を中断・再開可能
- 📊 **状態追跡** - 進捗モニタリング付きの明示的な状態管理
- ✅ **検証機能** - 保存前の設定検証機能内蔵
- 🪝 **可観測性** - ログとデバッグのためのフックシステム
- ☁️ **AWS Bedrock統合** - Bedrock経由でClaude 3.5 Sonnetを利用

## 前提条件

- Python 3.10 以上
- [uv](https://github.com/astral-sh/uv) パッケージマネージャー
- AWS認証情報の設定（Bedrockアクセス用）
- `us-east-1` リージョンで `claude-sonnet-4-5` モデルへのAWS Bedrockアクセス

## インストール

```bash
# uvでセットアップ
uv venv
uv sync

# AWS認証情報を設定（未設定の場合）
aws configure
```

## 使用方法

### 対話型セッション

エージェントとの対話を開始：

```bash
uv run python mimamori_strands_implementation.py
```

エージェントが以下の手順をガイドします：
1. **監視対象** - 何を監視したいか
2. **カメラ・センサー** - ハードウェア構成
3. **データメトリクス** - 記録するデータ
4. **アラート条件** - アラートをトリガーする条件
5. **通知設定** - アラートの送信方法
6. **検証** - 設定の確認と保存

**セッション管理:**
- 既存のセッションが自動検出されます
- 中断した場所から再開できます
- `status` と入力して進捗を確認
- `x` と入力して終了（進捗は保存されます）

### プログラマティック使用

Pythonコード内でエージェントを使用：

```python
from mimamori_strands_implementation import create_mimamori_agent

# エージェントを作成
agent = create_mimamori_agent(session_id="my-session")

# 会話を実行
result = agent("養鶏場の鶏の暑熱ストレスを監視したい")
print(result.message)
```

## 仕組み

### アーキテクチャ

```
ユーザー入力
    ↓
Agent (Claude 3.5 Sonnet via Bedrock)
    ↓
ツール選択（7つのツールが利用可能）
    ↓
Agent State 更新
    ↓
セッション永続化 (FileSessionManager)
    ↓
ユーザーへの応答
```

### 7つの専門ツール

1. **`set_monitoring_target`** - 監視対象の定義
2. **`configure_cameras`** - カメラとセンサーの設定
3. **`define_metrics`** - 記録するデータの指定
4. **`configure_alerts`** - アラート条件の設定
5. **`alert_send_to`** - 通知方法の設定
6. **`validate_and_save`** - 設定の検証と保存
7. **`check_progress`** - 現在の進捗確認

### 状態管理

エージェントの状態は以下を追跡します：
- 現在の設定ステージ
- 各コンポーネントで収集されたデータ
- 進捗率
- 検証ステータス

### 出力形式

エージェントは **MCP (Model Context Protocol) Request JSON** を生成します：

```json
{
  "jsonrpc": "2.0",
  "id": "uuid-here",
  "method": "execute_monitoring",
  "params": {
    "monitoring_id": "livestock_20250116_120000",
    "execution_config": {
      "target": { ... },
      "image_sources": [ ... ],
      "sensors": [ ... ],
      "metrics": [ ... ],
      "alert_rules": [ ... ],
      "notification_settings": { ... }
    }
  }
}
```

保存先: `mimamori_request.json`

## 対話例

```
You: 鶏の暑熱ストレスを監視したい

Agent: 鶏の暑熱ストレス監視の設定をお手伝いします。まず基本的な監視対象を
       設定しましょう。
       [実行: set_monitoring_target]
       ✓ 監視対象設定完了: 鶏暑熱ストレス監視

       次に、利用可能なカメラとセンサーについて教えてください。

You: 鶏舎内にカメラが2台と温度・湿度センサーがあります

Agent: [実行: configure_cameras]
       ✓ カメラ設定完了: 2台のカメラ、2つのセンサー

       監視で記録すべき具体的なデータは何ですか？

You: 鶏の総数、ストレス状態の鶏の数、ストレス比率を記録したい

Agent: [実行: define_metrics]
       ✓ メトリクス定義完了: 3つのメトリクス

       アラート条件を設定しますか？

You: はい、30%以上が暑熱ストレスを示したらアラートを出してください

Agent: [実行: configure_alerts]
       ✓ アラート条件設定完了: 1つのルール

       アラートが発生した際、通知をどのように送信しますか？

You: farm-alerts@example.com にメールを送信してください

Agent: [実行: alert_send_to]
       ✓ 通知設定完了: 1つの方法

       [実行: validate_and_save]
       ✅ 設定が正常に保存されました！

       概要:
       - タイトル: 鶏暑熱ストレス監視
       - カメラ: 2台
       - メトリクス: 3つ
       - アラートルール: 1つ

       監視リクエストは mimamori_request.json に保存されました。
```

## プロジェクト構成

```
079_ActNodeAgent/
├── mimamori_strands_implementation.py  # メイン実装（513行）
├── pyproject.toml                       # プロジェクト設定
├── uv.lock                              # 依存関係ロックファイル
├── .python-version                      # Pythonバージョン指定
├── .gitignore                           # Git無視ルール
├── README.md                            # 英語版README
├── README_ja.md                         # 日本語版README（このファイル）
├── LICENSE                              # MIT-0 ライセンス
├── docs/                                # ドキュメント
│   ├── CODE_EXPLANATION.md              # 詳細なコード解説
│   └── FILES_GUIDE.md                   # ファイル整理ガイド
├── run_strands_demo.sh                  # デモスクリプト
├── reset_sessions.sh                    # セッションクリーンアップスクリプト
└── sessions/                            # セッション保存先（自動生成）
```

## 高度な機能

### セッション管理

```bash
# 全セッションをリセット
./reset_sessions.sh

# または手動で
rm -rf ./sessions/*
```

### S3セッションストレージ

本番環境ではS3バックアップのセッションを使用：

```python
agent = create_mimamori_agent(
    session_id="production-001",
    use_s3=True  # セッションをS3に保存
)
```

必要なもの:
- S3バケット: `mimamori-sessions`
- S3アクセス権限を持つAWS認証情報

### フックと可観測性

実装には全てのツール呼び出しをログに記録するフックシステムが含まれています：

```
INFO:__main__:🔧 Calling tool: set_monitoring_target
DEBUG:__main__:   Input: {'title': '...', ...}
INFO:__main__:✓ Tool completed: set_monitoring_target
```

デバッグログを有効化：

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## ドキュメント

- **[コード解説](docs/CODE_EXPLANATION.md)** - 詳細な技術ドキュメント
- **[ファイルガイド](docs/FILES_GUIDE.md)** - プロジェクトファイル構成

## 開発

### テスト実行

```bash
uv run pytest
```

### コードフォーマット

```bash
uv run black mimamori_strands_implementation.py
```

## 使用技術

- **[Strands Agents](https://github.com/strands-ai/strands)** - AIエージェントフレームワーク
- **[AWS Bedrock](https://aws.amazon.com/bedrock/)** - マネージドAIサービス
- **[Claude 3.5 Sonnet](https://www.anthropic.com/claude)** - AnthropicのAIモデル
- **[uv](https://github.com/astral-sh/uv)** - 高速Pythonパッケージマネージャー

## ライセンス

このプロジェクトは [MIT-0 ライセンス](LICENSE) の下でライセンスされています。詳細はLICENSEファイルを参照してください。

## コントリビューション

コントリビューションを歓迎します！IssueやPull Requestをお気軽に送信してください。

## 謝辞

[Strands Agents](https://github.com/strands-ai/strands) フレームワークで構築され、AWS Bedrock経由でClaude 3.5 Sonnetを利用しています。
