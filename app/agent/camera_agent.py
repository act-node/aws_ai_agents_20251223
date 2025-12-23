from strands import Agent
from typing import Dict
from json import loads
import re
import json
from pydantic import BaseModel, Field
from typing import List, Dict

from app.config import AppConfig
from app.utils.common import Common

SYSTEM_PROMPT = """
        You are an AI expert in camera name matching.
        
        Your tasks:
        1. Compare the list of cameras selected by the user with the list of cameras available in the database
        2. Find which cameras from the user's selection can be matched with cameras in the database
        3. If the user selects cameras by index, use the order in the camera list
       
        Notes:
        - Use fuzzy matching, exact match not required
        - Confidence score from 0.0 to 1.0
        - If confidence < 0.7 then consider as no match
        - Provide unmatched cameras
        """

class CameraAgentOutput(BaseModel):
    matched_cameras: List[Dict[str, str]] = Field(description="List of matched cameras with id, name and title", example=[{"ai_cam_id": "cam_123", "display_name": "camera1", "gid": "43243242g432424f324234234", "key": "cam_123"}])
    unmatched_cameras: List[str] = Field(description="List of unmatched camera names")

class CameraAgent:
    @staticmethod
    def run(payload: Dict) -> Dict:
        matching_prompt = f"""
        User selected camera list: {json.dumps(payload.get("user_selected_cameras"), ensure_ascii=False)}
        Database camera list: {json.dumps(payload.get("cameras"), ensure_ascii=False)}
        Please analyze and match these cameras.
        """
        
        try:
            # Get AI matching result
            agent = Agent(
                model=AppConfig.BEDROCK_MODEL_CLAUDE_SONNET,
                system_prompt=SYSTEM_PROMPT, 
                tools=[])
            result = agent.structured_output(CameraAgentOutput, matching_prompt)

            return {
                "matched_cameras": result.matched_cameras,
                "unmatched_cameras": result.unmatched_cameras
            }
        except:
            print("Error matching_result ==> ")
            return {
                "matched_cameras": [],
                "unmatched_cameras": payload.get("user_selected_cameras")
            }