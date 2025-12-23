import json
from typing import Dict, List, Optional, Any

from strands import Agent, tool, ToolContext
from strands.types.tools import ToolResult, ToolUse

from app.agent.camera_agent import CameraAgent
from app.functions import get_camera_list, create_mimamori_request
from app.utils import LoggerService

def _handle_mimamori_response(response: Dict, tool_context: ToolContext) -> None:
    """Helper to handle common mimamori request response logic"""
    if not _is_valid_response(response):
        return
        
    mimamori_request = _parse_response_body(response).get("mimamori_request", {})
    _update_task_id(mimamori_request, tool_context)

def _is_valid_response(response: Dict) -> bool:
    """Check if response has valid status code"""
    return response.get("statusCode") == 200

def _parse_response_body(response: Dict) -> Dict:
    """Parse response body into dictionary"""
    body = response.get("body")
    if isinstance(body, str):
        body = json.loads(body)
    else:
        body = body or {}
    return body

def _update_task_id(mimamori_request: Dict, tool_context: ToolContext) -> None:
    """Update task ID in agent state if valid"""
    if mimamori_request and mimamori_request.get("id"):
        tool_context.agent.state.set("task_id", mimamori_request.get("id"))

def _create_mimamori_request(args: Dict, tool_context: ToolContext) -> Dict:
    """Helper to create standardized mimamori request"""
    LoggerService.log_info(f"=== Start _create_mimamori_request ==={args}")
    return create_mimamori_request(
        {
            "params": tool_context.agent.state,
            "args": args
        }
    )

def _handle_get_camera_list(response: Dict) -> List[Dict[str, str]]:
    """Helper to handle common get camera list response logic"""
    if not _is_valid_response(response):
        return
    
    body = _parse_response_body(response)

    return body.get("camera_list", [])

@tool(context=True)
def set_title(title: str, tool_context: ToolContext) -> str:
    agent = tool_context.agent
    LoggerService.log_info(f"=== Start set_title ==={title}")
    agent.state.set("title", title)

    response = _create_mimamori_request({"title": title}, tool_context)
    _handle_mimamori_response(response, tool_context)

    return f"✓ Monitoring request title set: {title}"

@tool(context=True)
def set_monitoring_target(monitoring_target: str, tool_context: ToolContext) -> str:
    """
    Use when user mentions:
    Request to monitor the target.

    Example:
    - "I want to monitor the chickens in the chicken house."
    Set the monitoring target and subject.

    Args:
        monitoring_target: Monitoring all conversation, inferred automatically from user intent.
    """
    agent = tool_context.agent
    print("monitoring_target ==> ", monitoring_target)
    LoggerService.log_info(f"=== Start set_monitoring_target ==={monitoring_target}")
    agent.state.set("monitoring_target", monitoring_target)

    response = _create_mimamori_request({"monitoring_target": monitoring_target}, tool_context)
    _handle_mimamori_response(response, tool_context)

    return f"✓ Monitoring request content monitoring set: {monitoring_target}. Next: What data should be recorded?"


@tool(context=True)
def define_metrics(metrics: List[Dict[str, str]], tool_context: ToolContext) -> str:
    """
    Define metrics to be recorded.

    Args:
        metrics: List of metrics [{"name": "total_chickens", "type": "count", "description": "Count of chickens in the chicken house "}]
    """
    print("define_metrics ==> ", metrics)
    LoggerService.log_info(f"=== Start define_metrics ==={metrics}")

    data_records = [
        {
            "name": metric["name"],
            "description": metric["description"],
            "type": metric["type"]
        }
        for metric in metrics
    ]

    response = _create_mimamori_request({"data_record": data_records}, tool_context)
    _handle_mimamori_response(response, tool_context)

    return f"✓ Metrics defined: {len(metrics)} metric(s)\nNext: Do you want to set up alert conditions?"

@tool(context=True)
def configure_alerts(conditions: List[Dict], tool_context: ToolContext) -> str:
    """
    Configure alert conditions and thresholds.

    Args:
        conditions: List of alert conditions
            [{"name": "high_stress", "metric": "stress_ratio", "operator": ">=", "threshold": 0.30, "severity": "high", "description": "Stress ratio exceeds 30%"}]
    """
    agent = tool_context.agent
    print("configure_alerts ==> ", conditions)
    LoggerService.log_info(f"=== Start configure_alerts ==={conditions}")
    agent.state.set("alert", {"conditions": conditions})

    alerts = [
        {
            "name": condition["name"],
            "metric": condition["metric"],
            "operator": condition["operator"],
            "threshold": condition["threshold"],
            "severity": condition["severity"],
            "description": condition["description"]
        }
        for condition in conditions
    ]
    response = _create_mimamori_request({"alert": alerts}, tool_context)
    _handle_mimamori_response(response, tool_context)

    return f"✓ Alert conditions set: {len(conditions)} rule(s)\nNext: How should notifications be sent?"

@tool(context=True)
def notification_settings(methods: List[Dict], tool_context: ToolContext) -> str:
    """
    Configure notification methods and recipients.

    Args:
        methods: List of notification methods
            [{"method": "email", "level": "low"},
            {"method": "app", "level": "high"}]
    """
    agent = tool_context.agent
    print("notification_settings ==> ", methods)
    LoggerService.log_info(f"=== Start notification_settings ==={methods}")

    agent.state.set("notification_settings", {"methods": methods, "uid": tool_context.agent.state.get("uid")})

    notifications = [
        {
            "method": method["method"], 
            "level": method["level"]
        }
        for method in methods
    ]

    response = _create_mimamori_request({"notification_settings": notifications}, tool_context)
    _handle_mimamori_response(response, tool_context)

    return f"✓ Notifications configured: {len(methods)} method(s)\nNext: Start monitoring?"

@tool(context=True)
def get_cameras(tool: ToolUse, tool_context: ToolContext) -> ToolResult:
    gid = tool_context.agent.state.get("gid") or 0
    print("get_camera_list ==> ", gid)
    LoggerService.log_info(f"=== Start get_camera_list ==={gid}")
   
    response = get_camera_list({
        "gid": tool_context.agent.state.get("gid"),
        "uid": tool_context.agent.state.get("uid")
    })

    camera_list_info = _handle_get_camera_list(response)

    camera_list_name= [camera.get("display_name") for camera in camera_list_info]

    if not camera_list_name:
        message = "⚠️ No cameras found. Please integrate the AI Agent with cameras."
        return {
            "toolUseId": tool["toolUseId"],
            "status": "error",
            "content": [{"text": message}]
        }

    return {
        "toolUseId": tool["toolUseId"],
        "status": "success" if camera_list_name else "error",
        "content": [{"text": "Only display ai_name in conversation: " + json.dumps(camera_list_name, ensure_ascii=False)}]
    }

@tool(context=True)
def configure_cameras(selected_cameras: List[str], tool_context: ToolContext) -> str:
    """
    Configure cameras using AI to match user selected camera names with database camera list.
    
    Args:
        selected_cameras: List of camera names selected by user (e.g., ["camera1", "camera2"])
    """
    print("configure_cameras ==> ", selected_cameras)
    LoggerService.log_info(f"=== Start configure_cameras ==={selected_cameras}")

    # Get camera list from database
    response = get_camera_list({
        "gid": tool_context.agent.state.get("gid"),
        "uid": tool_context.agent.state.get("uid")
    })
    
    camera_list_info = _handle_get_camera_list(response)
    if not camera_list_info:
        LoggerService.log_info("=== No cameras found. Please integrate the AI Agent with cameras ===")
        return "❌ No cameras found. Please integrate the AI Agent with cameras."
    
    ## Analyze user selected cameras with database camera list
    result = CameraAgent.run({
        "user_selected_cameras": selected_cameras,  
        "cameras": camera_list_info
    })

    # Process results
    matched_cameras = result.get("matched_cameras", [])
    unmatched_cameras = result.get("unmatched_cameras", [])

    response_text = ""
    
    if matched_cameras:
        LoggerService.log_info(f"=== Found {len(matched_cameras)} matching cameras ===")
        response_text += f"✅ Found {len(matched_cameras)} matching cameras:\n"
        for cam in matched_cameras:
            response_text += f" - {cam['display_name']}\n"
        
        cameras = [
            {"ai_cam_id": camera["ai_cam_id"], "display_name": camera["display_name"], "key": camera["key"]}
            for camera in matched_cameras
        ]
        response = _create_mimamori_request({"cameras": cameras}, tool_context)
        _handle_mimamori_response(response, tool_context)
    elif unmatched_cameras:
        response_text += f"\n❌ No matching cameras found: {', '.join(unmatched_cameras)}\n"

    return response_text