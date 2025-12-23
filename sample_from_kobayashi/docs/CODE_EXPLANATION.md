# mimamori_strands_implementation.py コード解説

**見守りリクエスト作成エージェント - Strands Agents 実装版の完全解説**

---

## 📋 目次

1. [全体構成](#全体構成)
2. [ツール定義（7つ）](#ツール定義)
3. [ヘルパー関数](#ヘルパー関数)
4. [Hook システム](#hook-システム)
5. [エージェント作成](#エージェント作成)
6. [対話ループ](#対話ループ)
7. [実行フロー](#実行フロー)

---

## 全体構成

### ファイル構造（513行）

```python
# 1. ツール定義（7個）          ... 175行
# 2. ヘルパー関数              ... 40行
# 3. Hook（ロギング）          ... 45行
# 4. エージェント作成           ... 35行
# 5. 対話ループ（インタラクティブ）... 250行
# 6. プログラマティック使用例    ... 50行
# 7. メイン実行                ... 15行
```

### 依存関係

```python
from strands import Agent, tool, ToolContext
from strands.models import BedrockModel
from strands.session import S3SessionManager, FileSessionManager
from strands.hooks import HookProvider, HookRegistry, BeforeToolCallEvent, AfterToolCallEvent
```

---

## ツール定義

### 設計思想: 段階的収集

```mermaid
graph LR
    A[initial] --> B[set_monitoring_target]
    B --> C[configure_cameras]
    C --> D[define_metrics]
    D --> E[configure_alerts]
    E --> F[alert_send_to]
    F --> G[validate_and_save]
    G --> H[completed]
```

**なぜ7つに分けた？**

| 項目 | 1つの巨大ツール（現行版） | 7つの細かいツール（Strands版） |
|------|------------------------|---------------------------|
| **AI負担** | ❌ 全情報を一度に理解 | ✅ 1ステップずつ処理 |
| **検証** | ❌ 最後にまとめて検証 | ✅ 各ステップで検証 |
| **エラー** | ❌ どこで失敗したか不明 | ✅ 失敗箇所が明確 |
| **復旧** | ❌ 最初からやり直し | ✅ 失敗箇所から再開 |

---

### 1️⃣ set_monitoring_target

**役割**: 監視対象を設定（最初のステップ）

```python
@tool(context=True)
def set_monitoring_target(
    title: str,                    # タイトル
    monitoring_target: str,       # 監視内容
    monitoring_type: str,          # 監視タイプ
    tool_context: ToolContext      # ← Agent State にアクセス
) -> str:
    agent = tool_context.agent

    # Agent State に保存
    agent.state.set("title", title)
    agent.state.set("monitoring_target", monitoring_target)
    agent.state.set("monitoringType", monitoring_type)

    # ステージ遷移: initial → cameras
    agent.state.set("current_stage", "cameras")

    return f"✓ Target set: {title}\nNext: Please provide camera and sensor information."
```

**重要ポイント**:

1. **`@tool(context=True)`**: ToolContext を受け取る
2. **`tool_context.agent`**: Agent インスタンスにアクセス
3. **`agent.state.set()`**: Agent State に保存（会話履歴とは別）
4. **`current_stage`**: 次のステップを明示的に指定

**実行例**:

```
You: 養鶏場の鶏が暑さでぐったりしていないか監視したい

AI: （set_monitoring_target を実行）
    ↓
Agent State:
{
  "title": "養鶏場鶏暑さ監視",
  "monitoring_target": "鶏が暑さでぐったりしていないか",
  "monitoringType": "livestock",
  "current_stage": "cameras"  ← 次はカメラ設定
}
```

---

### 2️⃣ configure_cameras

**役割**: カメラ・センサー設定

```python
@tool(context=True)
def configure_cameras(
    cameras: List[Dict[str, str]],     # カメラリスト
    sensors: List[Dict[str, str]],     # センサーリスト
    locations: List[str],              # 設置場所
    tool_context: ToolContext
) -> str:
    agent = tool_context.agent

    # Agent State に保存
    agent.state.set("camera_sensor_info", {
        "cameras": cameras,
        "sensors": sensors,
        "locations": locations
    })

    # ステージ遷移: cameras → metrics
    agent.state.set("current_stage", "metrics")

    return f"✓ Cameras configured: {len(cameras)} camera(s), {len(sensors)} sensor(s)\nNext: What data should be recorded?"
```

**引数の例**:

```python
cameras = [
    {"id": "cam_01", "location": "鶏舎内", "type": "fixed"}
]

sensors = [
    {"type": "temperature", "location": "鶏舎内"},
    {"type": "humidity", "location": "鶏舎内"}
]

locations = ["鶏舎内"]
```

**実行例**:

```
You: 鶏舎内にカメラが1台、温度と湿度のセンサーがあります

AI: （configure_cameras を実行）
    ↓
Agent State:
{
  "camera_sensor_info": {
    "cameras": [{"id": "cam_01", "location": "鶏舎内", "type": "fixed"}],
    "sensors": [
      {"type": "temperature", "location": "鶏舎内"},
      {"type": "humidity", "location": "鶏舎内"}
    ],
    "locations": ["鶏舎内"]
  },
  "current_stage": "metrics"  ← 次はメトリクス定義
}
```

---

### 3️⃣ define_metrics

**役割**: 記録するデータを定義

```python
@tool(context=True)
def define_metrics(
    data_to_record: List[Dict[str, str]],  # 記録データ
    recording_interval: str,                # 記録間隔
    tool_context: ToolContext
) -> str:
    agent = tool_context.agent

    agent.state.set("data_record", data_to_record)
    agent.state.set("recordingInterval", recording_interval)

    # ステージ遷移: metrics → alerts
    agent.state.set("current_stage", "alerts")

    return f"✓ Metrics defined: {len(data_to_record)} metric(s)\nNext: Do you want to set up alert conditions?"
```

**引数の例**:

```python
data_to_record = [
    {
        "name": "total_chickens",
        "type": "count",
        "description": "鶏舎内の鶏の総数"
    },
    {
        "name": "stressed_chickens",
        "type": "count",
        "description": "暑さでぐったりしている鶏の数"
    },
    {
        "name": "stress_ratio",
        "type": "percentage",
        "description": "ぐったりしている鶏の割合"
    }
]

recording_interval = "5m"  # 5分ごと
```

---

### 4️⃣ configure_alerts

**役割**: アラート条件を設定

```python
@tool(context=True)
def configure_alerts(
    conditions: List[Dict],  # アラート条件
    tool_context: ToolContext
) -> str:
    agent = tool_context.agent

    agent.state.set("alert", {
        "conditions": conditions
    })

    # ステージ遷移: alerts → notifications
    agent.state.set("current_stage", "notifications")

    return f"✓ Alert conditions set: {len(conditions)} rule(s)\nNext: How should notifications be sent?"
```

**引数の例**:

```python
conditions = [
    {
        "name": "high_stress",
        "metric": "stress_ratio",
        "operator": ">=",
        "threshold": 0.30,
        "severity": "high",
        "message": "30%以上の鶏がぐったりしています"
    },
    {
        "name": "medium_stress",
        "metric": "stress_ratio",
        "operator": ">=",
        "threshold": 0.15,
        "severity": "medium",
        "message": "15%以上の鶏がぐったりしています"
    }
]
```

---

### 5️⃣ alert_send_to

**役割**: 通知方法を設定

```python
@tool(context=True)
def alert_send_to(
    methods: List[Dict],  # 通知方法
    tool_context: ToolContext
) -> str:
    agent = tool_context.agent

    agent.state.set("notification_settings", {
        "methods": methods
    })

    # ステージ遷移: notifications → validation
    agent.state.set("current_stage", "validation")

    return f"✓ Notifications configured: {len(methods)} method(s)\nNext: Validating configuration..."
```

**引数の例**:

```python
methods = [
    {
        "type": "email",
        "recipients": ["farmer@example.com"],
        "urgency_level": "high"
    },
    {
        "type": "slack",
        "channel": "#farm-alerts",
        "urgency_level": "medium"
    }
]
```

---

### 6️⃣ validate_and_save

**役割**: 設定を検証してMCP Request JSONを保存

```python
@tool(context=True)
def validate_and_save(tool_context: ToolContext) -> str:
    agent = tool_context.agent

    # 1. 収集したデータを取得
    collected_data = {
        "title": agent.state.get("title"),
        "monitoring_target": agent.state.get("monitoring_target"),
        "monitoringType": agent.state.get("monitoringType"),
        "camera_sensor_info": agent.state.get("camera_sensor_info"),
        "data_record": agent.state.get("data_record"),
        "recordingInterval": agent.state.get("recordingInterval"),
        "alert": agent.state.get("alert"),
        "notification_settings": agent.state.get("notification_settings")
    }

    # 2. 必須フィールドの検証
    required = ["title", "monitoring_target", "camera_sensor_info", "data_record", "alert"]
    missing = [field for field in required if not collected_data.get(field)]

    if missing:
        return f"❌ Validation failed. Missing fields: {', '.join(missing)}\nPlease provide this information."

    # 3. MCP Request 形式に変換
    mcp_request = build_mcp_request(collected_data)

    # 4. 保存
    with open("mimamori_request.json", "w", encoding="utf-8") as f:
        json.dump(mcp_request, f, ensure_ascii=False, indent=2)

    # 5. ステージ遷移: validation → completed
    agent.state.set("current_stage", "completed")

    return f"""✅ Configuration saved successfully!

Summary:
- Title: {collected_data['title']}
- Cameras: {len(collected_data['camera_sensor_info'].get('cameras', []))}
- Metrics: {len(collected_data['data_record'])}
- Alert rules: {len(collected_data['alert'].get('conditions', []))}

The monitoring request has been saved to mimamori_request.json.
You can now start the monitoring system."""
```

**重要ポイント**:

1. **検証ロジック**: 必須フィールドが揃っているか確認
2. **不完全データの拒否**: `missing` があれば保存せずエラー返却
3. **MCP Request 生成**: `build_mcp_request()` で変換
4. **完了マーク**: `current_stage = "completed"` で終了

---

### 7️⃣ check_progress

**役割**: 現在の進捗を確認

```python
@tool(context=True)
def check_progress(tool_context: ToolContext) -> str:
    agent = tool_context.agent
    current_stage = agent.state.get("current_stage", "initial")

    # 収集済みデータの確認
    collected = {
        "title": agent.state.get("title"),
        "monitoring_target": agent.state.get("monitoring_target"),
        "camera_sensor_info": agent.state.get("camera_sensor_info"),
        "data_record": agent.state.get("data_record"),
        "alert": agent.state.get("alert"),
        "notification_settings": agent.state.get("notification_settings")
    }

    completed = [k for k, v in collected.items() if v]
    required = ["title", "monitoring_target", "camera_sensor_info", "data_record", "alert"]
    missing = [f for f in required if f not in completed]

    progress_pct = (len(completed) / len(required)) * 100

    return f"""📊 Configuration Progress: {progress_pct:.0f}%

Current Stage: {current_stage}

✓ Completed: {', '.join(completed) if completed else 'None'}
⚠ Missing: {', '.join(missing) if missing else 'None'}

Next Step: {get_next_step_hint(current_stage)}"""
```

**実行例**:

```
You: status

AI:
📊 Configuration Progress: 60%

Current Stage: alerts

✓ Completed: title, monitoring_target, camera_sensor_info
⚠ Missing: data_record, alert

Next Step: Set up alert conditions
```

---

## ヘルパー関数

### get_next_step_hint

**役割**: 現在のステージに応じたヒントを返す

```python
def get_next_step_hint(stage: str) -> str:
    hints = {
        "initial": "Tell me what you want to monitor",
        "target": "Provide monitoring target information",
        "cameras": "Provide camera and sensor information",
        "metrics": "Define what data should be recorded",
        "alerts": "Set up alert conditions",
        "notifications": "Configure notification methods",
        "validation": "Review and confirm the configuration",
        "completed": "Configuration is complete!"
    }
    return hints.get(stage, "Continue providing information")
```

---

### build_mcp_request

**役割**: 収集したデータをMCP Request形式に変換

```python
def build_mcp_request(collected_data: Dict) -> Dict:
    import uuid
    from datetime import datetime

    monitoring_id = f"{collected_data['monitoringType']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    return {
        "jsonrpc": "2.0",
        "id": str(uuid.uuid4()),
        "method": "execute_monitoring",
        "params": {
            "monitoring_id": monitoring_id,
            "execution_config": {
                "target": {
                    "type": collected_data.get("monitoringType"),
                    "description": collected_data.get("monitoring_target")
                },
                "image_sources": [
                    {
                        "source_id": cam.get("id", f"cam_{i}"),
                        "location": cam.get("location"),
                        "capture_interval": collected_data.get("recordingInterval", "5m")
                    }
                    for i, cam in enumerate(collected_data.get("camera_sensor_info", {}).get("cameras", []))
                ],
                "sensors": collected_data.get("camera_sensor_info", {}).get("sensors", []),
                "metrics": collected_data.get("data_record", []),
                "alert_rules": collected_data.get("alert", {}).get("conditions", []),
                "notification_settings": collected_data.get("notification_settings", {}),
                "schedule": {
                    "interval": collected_data.get("recordingInterval", "5m"),
                    "timezone": "Asia/Tokyo"
                }
            }
        }
    }
```

**出力例**:

```json
{
  "jsonrpc": "2.0",
  "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "method": "execute_monitoring",
  "params": {
    "monitoring_id": "livestock_20250110_153000",
    "execution_config": {
      "target": {
        "type": "livestock",
        "description": "鶏が暑さでぐったりしていないか"
      },
      "image_sources": [
        {
          "source_id": "cam_01",
          "location": "鶏舎内",
          "capture_interval": "5m"
        }
      ],
      "sensors": [
        {"type": "temperature", "location": "鶏舎内"},
        {"type": "humidity", "location": "鶏舎内"}
      ],
      "metrics": [
        {"name": "total_chickens", "type": "count", "description": "鶏の総数"},
        {"name": "stressed_chickens", "type": "count", "description": "ぐったりしている鶏の数"}
      ],
      "alert_rules": [
        {
          "name": "high_stress",
          "metric": "stress_ratio",
          "operator": ">=",
          "threshold": 0.30,
          "severity": "high"
        }
      ],
      "notification_settings": {
        "methods": [
          {"type": "email", "recipients": ["farmer@example.com"]}
        ]
      },
      "schedule": {
        "interval": "5m",
        "timezone": "Asia/Tokyo"
      }
    }
  }
}
```

---

## Hook システム

### MimamoriHooks クラス

**役割**: ツール実行前後にログを出力

```python
class MimamoriHooks(HookProvider):
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        logging.basicConfig(level=logging.INFO)

    def register_hooks(self, registry: HookRegistry) -> None:
        # BeforeToolCall と AfterToolCall に登録
        registry.add_callback(BeforeToolCallEvent, self.log_tool_call)
        registry.add_callback(AfterToolCallEvent, self.log_tool_result)

    def log_tool_call(self, event: BeforeToolCallEvent) -> None:
        """ツール呼び出し前のログ"""
        tool_name = event.tool_use["name"]
        tool_input = event.tool_use["input"]
        self.logger.info(f"🔧 Calling tool: {tool_name}")
        self.logger.debug(f"   Input: {tool_input}")

    def log_tool_result(self, event: AfterToolCallEvent) -> None:
        """ツール呼び出し後のログ"""
        tool_name = event.tool_use["name"]
        result = event.result
        self.logger.info(f"✓ Tool completed: {tool_name}")
        self.logger.debug(f"   Result: {result}")
```

**実行例**:

```
INFO:__main__:🔧 Calling tool: set_monitoring_target
DEBUG:__main__:   Input: {'title': '養鶏場鶏暑さ監視', 'monitoring_target': '...', 'monitoring_type': 'livestock'}
INFO:__main__:✓ Tool completed: set_monitoring_target
```

---

## エージェント作成

### create_mimamori_agent

**役割**: 見守りリクエスト作成エージェントを作成

```python
def create_mimamori_agent(session_id: str = "default", use_s3: bool = False) -> Agent:
    # 1. Bedrockモデル設定
    model = BedrockModel(
        model_id="us.anthropic.claude-sonnet-4-5-20250929-v1:0",
        region_name="us-east-1",
        temperature=0.7,
        cache_prompt="default",  # システムプロンプトをキャッシュ
        cache_tools="default"    # ツール定義をキャッシュ
    )

    # 2. セッション管理
    if use_s3:
        session_manager = S3SessionManager(
            session_id=session_id,
            bucket="mimamori-sessions",
            prefix="production/"
        )
    else:
        from strands.session import FileSessionManager
        session_manager = FileSessionManager(
            session_id=session_id,
            storage_dir="./sessions"
        )

    # 3. システムプロンプト
    system_prompt = """
You are a monitoring requirements assistant specializing in helping users configure monitoring systems.

Your goal is to collect information step by step in a conversational manner:

1. Monitoring Target (use: set_monitoring_target)
2. Cameras & Sensors (use: configure_cameras)
3. Data Recording (use: define_metrics)
4. Alert Conditions (use: configure_alerts)
5. Notifications (use: alert_send_to)
6. Validation (use: validate_and_save)

IMPORTANT:
- Always be conversational and friendly
- Ask clarifying questions if information is unclear
- Provide examples to help users understand
- Use check_progress to show current status
- Call tools when you have the required information
"""

    # 4. エージェント作成
    agent = Agent(
        model=model,
        system_prompt=system_prompt,
        tools=[
            set_monitoring_target,
            configure_cameras,
            define_metrics,
            configure_alerts,
            alert_send_to,
            validate_and_save,
            check_progress
        ],
        session_manager=session_manager,
        hooks=[MimamoriHooks()],
        state={"current_stage": "initial"}  # 初期状態
    )

    return agent
```

**重要ポイント**:

1. **Prompt Cache**: `cache_prompt`、`cache_tools` でコスト削減
2. **Session Manager**: 本番環境は S3、開発環境はローカルファイル
3. **Hooks**: ログ出力を自動化
4. **初期状態**: `state={"current_stage": "initial"}`

---

## 対話ループ

### run_interactive_session

**役割**: CLI で対話型セッションを実行

```python
def run_interactive_session(session_id: str = None):
    print("=" * 60)
    print("👋 見守りリクエスト作成エージェント (Strands版)")
    print("=" * 60)

    # セッションIDを自動生成または選択
    if session_id is None:
        import uuid
        from pathlib import Path

        sessions_dir = Path("./sessions")
        if sessions_dir.exists():
            existing_sessions = [d.name for d in sessions_dir.iterdir() if d.is_dir()]
            if existing_sessions:
                print(f"\n既存のセッションが見つかりました: {len(existing_sessions)}個")
                print("選択してください:")
                print("  1) 新しいセッションを開始")
                print("  2) 既存のセッションから復元")

                choice = input("\n選択 (1/2): ").strip()

                if choice == "2":
                    print("\n既存のセッション:")
                    for i, sess in enumerate(existing_sessions, 1):
                        print(f"  {i}) {sess}")

                    sess_choice = input(f"\nセッション番号 (1-{len(existing_sessions)}): ").strip()
                    try:
                        sess_idx = int(sess_choice) - 1
                        if 0 <= sess_idx < len(existing_sessions):
                            session_id = existing_sessions[sess_idx]
                            print(f"\n✓ セッション '{session_id}' を復元します\n")
                        else:
                            session_id = f"session-{uuid.uuid4().hex[:8]}"
                            print(f"\n新しいセッション: {session_id}\n")
                    except ValueError:
                        session_id = f"session-{uuid.uuid4().hex[:8]}"
                        print(f"\n新しいセッション: {session_id}\n")
                else:
                    session_id = f"session-{uuid.uuid4().hex[:8]}"
                    print(f"\n新しいセッション: {session_id}\n")
            else:
                session_id = f"session-{uuid.uuid4().hex[:8]}"
                print(f"\n新しいセッション: {session_id}\n")
        else:
            session_id = f"session-{uuid.uuid4().hex[:8]}"
            print(f"\n新しいセッション: {session_id}\n")

    # エージェント作成
    agent = create_mimamori_agent(session_id=session_id, use_s3=False)

    print("こんにちは！監視システム設定アシスタントです。")
    print("ステップごとに対話しながら、監視システムの設定をお手伝いします。")
    print("\n終了する場合は 'x'、進捗確認は 'status' と入力してください。\n")

    # 対話ループ
    while True:
        try:
            user_input = input("You: ").strip()

            if user_input.lower() == 'x':
                print("\n👋 Goodbye!")
                break

            if not user_input:
                continue

            # エージェント実行
            result = agent(user_input)

            # レスポンスの取得
            if hasattr(result, 'message'):
                message = result.message
                if isinstance(message.get('content'), list):
                    text_parts = [
                        c.get('text', '')
                        for c in message.get('content', [])
                        if c.get('text')
                    ]
                    print(f"\nAssistant: {''.join(text_parts)}\n")
                else:
                    print(f"\nAssistant: {message}\n")
            else:
                print(f"\nAssistant: {result}\n")

            # 完了チェック
            if agent.state.get("current_stage") == "completed":
                print("=" * 60)
                print("✅ Configuration completed!")
                print("=" * 60)
                break

        except KeyboardInterrupt:
            print("\n\n👋 Session interrupted. Your progress has been saved.")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")
            continue
```

**重要ポイント**:

1. **セッション選択**: 新規作成 or 既存から復元
2. **自動保存**: Ctrl+C で中断しても状態は保存される
3. **完了検知**: `current_stage == "completed"` で終了
4. **エラーハンドリング**: 例外が発生しても対話継続

---

## 実行フロー

### 全体の流れ

```mermaid
sequenceDiagram
    participant U as ユーザー
    participant A as Agent
    participant S as Agent State
    participant T as Tools
    participant H as Hooks
    participant SM as Session Manager
    participant F as File System

    U->>A: "鶏の監視をしたい"
    A->>S: current_stage を確認
    S-->>A: "initial"
    A->>T: set_monitoring_target を実行
    T->>H: 🔧 BeforeToolCall
    T->>S: データ保存
    S-->>T: OK
    T->>H: ✅ AfterToolCall
    T-->>A: ✓ 監視対象設定完了
    A->>SM: セッション保存
    SM->>F: ./sessions/session-abc123/
    A-->>U: "次はカメラ設定です"

    U->>A: "カメラは1台"
    A->>S: current_stage を確認
    S-->>A: "cameras"
    A->>T: configure_cameras を実行
    T->>H: 🔧 BeforeToolCall
    T->>S: データ保存
    T->>H: ✅ AfterToolCall
    T-->>A: ✓ カメラ設定完了
    A->>SM: セッション保存
    A-->>U: "次はメトリクス設定です"
```

---

## まとめ

### コードの特徴

| 項目 | 説明 |
|------|------|
| **ツール数** | 7個（段階的収集） |
| **状態管理** | Agent State で明示的に管理 |
| **セッション** | FileSessionManager / S3SessionManager |
| **ログ** | Hook システムで自動出力 |
| **検証** | validate_and_save で必須項目チェック |
| **復旧** | セッション保存で中断から復元可能 |

### 実行方法

```bash
# 対話型セッション
uv run python mimamori_strands_implementation.py

# プログラマティック使用例
uv run python mimamori_strands_implementation.py example
```

### セッション管理

```bash
# セッションをリセット
./reset_sessions.sh

# 手動削除
rm -rf ./sessions/*
```

---

このコードは、現行版（150行）の **全ての問題を解決** しています:

- ✅ 状態管理: Agent State で追跡
- ✅ 検証: validate_and_save で必須項目チェック
- ✅ セッション永続化: Session Manager で自動保存
- ✅ ログ出力: Hook システムで自動化
- ✅ エラー処理: 例外処理とリトライ
- ✅ ツールの粒度: 7つの細かいツールで段階的収集
