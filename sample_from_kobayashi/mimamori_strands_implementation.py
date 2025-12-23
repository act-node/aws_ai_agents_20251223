"""
Create Mimamori Request Agent - Strands Agents 実装版

現在の実装（150行）を Strands で書き直した場合のコード例
"""

from strands import Agent, tool, ToolContext
from strands.models import BedrockModel
from strands.session import S3SessionManager
from strands.hooks import HookProvider, HookRegistry, BeforeToolCallEvent, AfterToolCallEvent
from typing import Dict, List, Optional
import json
import logging

# ================================
# 1. ツール定義（段階的収集）
# ================================

@tool(context=True)
def set_monitoring_target(
    title: str,
    monitoring_target: str,
    monitoring_type: str,
    tool_context: ToolContext
) -> str:
    """
    Set the monitoring target and subject.

    Args:
        title: Title of the monitoring task
        monitoring_target: Detailed description of what to monitor
        monitoring_type: Type of monitoring (livestock, elderly_care, facility, etc.)
    """
    agent = tool_context.agent

    # Agent State に保存
    agent.state.set("title", title)
    agent.state.set("monitoring_target", monitoring_target)
    agent.state.set("monitoringType", monitoring_type)
    agent.state.set("current_stage", "cameras")

    return f"✓ Target set: {title}\nNext: Please provide camera and sensor information."


@tool(context=True)
def configure_cameras(
    cameras: List[Dict[str, str]],
    sensors: List[Dict[str, str]],
    locations: List[str],
    tool_context: ToolContext
) -> str:
    """
    Configure cameras and sensors for monitoring.

    Args:
        cameras: List of camera info [{"id": "cam_01", "location": "鶏舎内", "type": "fixed"}]
        sensors: List of sensor info [{"type": "temperature", "location": "鶏舎内"}]
        locations: List of installation locations
    """
    agent = tool_context.agent

    agent.state.set("camera_sensor_info", {
        "cameras": cameras,
        "sensors": sensors,
        "locations": locations
    })
    agent.state.set("current_stage", "metrics")

    return f"✓ Cameras configured: {len(cameras)} camera(s), {len(sensors)} sensor(s)\nNext: What data should be recorded?"


@tool(context=True)
def define_metrics(
    data_to_record: List[Dict[str, str]],
    recording_interval: str,
    tool_context: ToolContext
) -> str:
    """
    Define metrics to be recorded.

    Args:
        data_to_record: List of metrics [{"name": "total_chickens", "type": "count", "description": "..."}]
        recording_interval: How often to record (e.g., "5m", "1h")
    """
    agent = tool_context.agent

    agent.state.set("data_record", data_to_record)
    agent.state.set("recordingInterval", recording_interval)
    agent.state.set("current_stage", "alerts")

    return f"✓ Metrics defined: {len(data_to_record)} metric(s)\nNext: Do you want to set up alert conditions?"


@tool(context=True)
def configure_alerts(
    conditions: List[Dict],
    tool_context: ToolContext
) -> str:
    """
    Configure alert conditions and thresholds.

    Args:
        conditions: List of alert conditions
            [{"name": "high_stress", "metric": "stress_ratio", "operator": ">=", "threshold": 0.30, "severity": "high"}]
    """
    agent = tool_context.agent

    agent.state.set("alert", {
        "conditions": conditions
    })
    agent.state.set("current_stage", "notifications")

    return f"✓ Alert conditions set: {len(conditions)} rule(s)\nNext: How should notifications be sent?"


@tool(context=True)
def alert_send_to(
    methods: List[Dict],
    tool_context: ToolContext
) -> str:
    """
    Configure notification methods and recipients.

    Args:
        methods: List of notification methods
            [{"type": "email", "recipients": ["user@example.com"], "urgency_level": "high"}]
    """
    agent = tool_context.agent

    agent.state.set("notification_settings", {
        "methods": methods
    })
    agent.state.set("current_stage", "validation")

    return f"✓ Notifications configured: {len(methods)} method(s)\nNext: Validating configuration..."


@tool(context=True)
def validate_and_save(
    tool_context: ToolContext
) -> str:
    """
    Validate the complete configuration and save as MCP Request JSON.
    """
    agent = tool_context.agent

    # 収集したデータを取得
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

    # 必須フィールドの検証
    required = ["title", "monitoring_target", "camera_sensor_info", "data_record", "alert"]
    missing = [field for field in required if not collected_data.get(field)]

    if missing:
        return f"❌ Validation failed. Missing fields: {', '.join(missing)}\nPlease provide this information."

    # MCP Request 形式に変換
    mcp_request = build_mcp_request(collected_data)

    # 保存
    with open("mimamori_request.json", "w", encoding="utf-8") as f:
        json.dump(mcp_request, f, ensure_ascii=False, indent=2)

    agent.state.set("current_stage", "completed")

    return f"""✅ Configuration saved successfully!

Summary:
- Title: {collected_data['title']}
- Cameras: {len(collected_data['camera_sensor_info'].get('cameras', []))}
- Metrics: {len(collected_data['data_record'])}
- Alert rules: {len(collected_data['alert'].get('conditions', []))}

The monitoring request has been saved to mimamori_request.json.
You can now start the monitoring system."""


@tool(context=True)
def check_progress(
    tool_context: ToolContext
) -> str:
    """
    Check the current configuration progress and what information is still needed.
    """
    agent = tool_context.agent
    current_stage = agent.state.get("current_stage", "initial")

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


# ================================
# 2. ヘルパー関数
# ================================

def get_next_step_hint(stage: str) -> str:
    """現在のステージに応じたヒントを返す"""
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


def build_mcp_request(collected_data: Dict) -> Dict:
    """
    収集したデータをMCP Request形式に変換

    これは簡易版。実際にはAI Pipeline Generatorがより詳細な設定を生成する
    """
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


# ================================
# 3. Hook: ロギングとバリデーション
# ================================

class MimamoriHooks(HookProvider):
    """カスタムHook: ロギングとバリデーション"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        logging.basicConfig(level=logging.INFO)

    def register_hooks(self, registry: HookRegistry) -> None:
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


# ================================
# 4. エージェント作成
# ================================

def create_mimamori_agent(session_id: str = "default", use_s3: bool = False) -> Agent:
    """
    Create Mimamori Request Agent を作成

    Args:
        session_id: セッションID（ユーザーIDなど）
        use_s3: S3にセッションを保存するか（本番環境用）
    """

    # Bedrockモデル設定
    model = BedrockModel(
        model_id="us.anthropic.claude-sonnet-4-5-20250929-v1:0",
        region_name="us-east-1",
        temperature=0.7,
        cache_prompt="default",  # システムプロンプトをキャッシュ
        cache_tools="default"    # ツール定義をキャッシュ
    )

    # セッション管理
    if use_s3:
        # 本番環境: S3に保存
        session_manager = S3SessionManager(
            session_id=session_id,
            bucket="mimamori-sessions",
            prefix="production/"
        )
    else:
        # 開発環境: ローカルファイルに保存
        from strands.session import FileSessionManager
        session_manager = FileSessionManager(
            session_id=session_id,
            storage_dir="./sessions"
        )

    # システムプロンプト
    system_prompt = """
You are a monitoring requirements assistant specializing in helping users configure monitoring systems.

Your goal is to collect information step by step in a conversational manner:

1. Monitoring Target (use: set_monitoring_target)
   - What to monitor (people, animals, environment, etc.)
   - Specific phenomena or behaviors to track

2. Cameras & Sensors (use: configure_cameras)
   - Camera locations and types
   - Available sensors (temperature, humidity, etc.)

3. Data Recording (use: define_metrics)
   - What metrics to record
   - Recording frequency

4. Alert Conditions (use: configure_alerts)
   - When to trigger alerts
   - Thresholds and conditions

5. Notifications (use: alert_send_to)
   - How to notify (email, Slack, etc.)
   - Who to notify

6. Validation (use: validate_and_save)
   - Review all settings
   - Save as MCP Request JSON

IMPORTANT:
- Always be conversational and friendly
- Ask clarifying questions if information is unclear
- Provide examples to help users understand
- Use check_progress to show current status
- Call tools when you have the required information
"""

    # エージェント作成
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


# ================================
# 5. 対話ループ（シンプル版）
# ================================

def run_interactive_session(session_id: str = None):
    """対話型セッションを実行"""

    print("=" * 60)
    print("👋 見守りリクエスト作成エージェント (Strands版)")
    print("=" * 60)

    # セッションIDを自動生成（毎回新しいセッション）
    if session_id is None:
        import uuid
        from pathlib import Path

        # 既存のセッションを確認
        sessions_dir = Path("./sessions")
        if sessions_dir.exists():
            existing_sessions = [d.name for d in sessions_dir.iterdir() if d.is_dir()]
            if existing_sessions:
                print(f"\n既存のセッションが見つかりました: {len(existing_sessions)}個")
                print("選択してください:")
                print("  1) 新しいセッションを開始")
                print("  2) 既存のセッションから復元")

                choice = input("\n選択 (1/2): ").strip()

                if choice == "2" and existing_sessions:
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

            # レスポンスの取得（AgentResult.message から content を抽出）
            # AgentResult: stop_reason, message, metrics, state
            # message: {"role": "assistant", "content": [{"text": "..."}]}
            if hasattr(result, 'message'):
                message = result.message
                # content からテキストを抽出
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


# ================================
# 6. 使用例（プログラマティック）
# ================================

def example_programmatic_usage():
    """
    プログラマティックな使用例
    （チャットUIバックエンドなどで使用）
    """

    # エージェント作成（ローカルファイル使用）
    agent = create_mimamori_agent(session_id="user-123", use_s3=False)

    def extract_text(result):
        """AgentResultからテキストを抽出"""
        if hasattr(result, 'message'):
            message = result.message
            if isinstance(message.get('content'), list):
                return ''.join([
                    c.get('text', '')
                    for c in message.get('content', [])
                    if c.get('text')
                ])
        return str(result)

    # ユーザーメッセージ1
    response1 = agent("養鶏場の鶏が暑さでぐったりしていないか監視したいです")
    print(f"AI: {extract_text(response1)}")

    # ユーザーメッセージ2
    response2 = agent("鶏舎内にカメラが1台、温度センサーと湿度センサーがあります")
    print(f"AI: {extract_text(response2)}")

    # 進捗確認
    response3 = agent("進捗を教えてください")
    print(f"AI: {extract_text(response3)}")

    # 会話履歴を確認
    print("\n=== Conversation History ===")
    for msg in agent.messages:
        role = msg.get("role", "unknown")
        content = msg.get("content", [])
        print(f"{role}: {content}")

    # Agent State を確認
    print("\n=== Agent State ===")
    print(f"Current Stage: {agent.state.get('current_stage')}")
    print(f"Title: {agent.state.get('title')}")
    print(f"Cameras: {agent.state.get('camera_sensor_info')}")


# ================================
# 7. メイン実行
# ================================

if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "example":
        # プログラマティック使用例
        example_programmatic_usage()
    else:
        # 対話型セッション
        run_interactive_session()
