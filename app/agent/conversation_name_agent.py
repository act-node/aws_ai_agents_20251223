from typing import Dict
from strands import Agent
from app.config import AppConfig
from app.utils.common import Common

class ConversationNameAgent:
    @staticmethod
    def run(payload: Dict) -> Dict:
        print("Start conversation_name_agent ==> ")
        agent = Agent(
            model=AppConfig.BEDROCK_MODEL_CLAUDE_SONNET,
            system_prompt=SYSTEM_PROMPT,
        )

        response = agent(payload.get("conversation"))

        message_content = Common.handle_strands_agent_response(response)

        print("conversation_name_agent ==> ", message_content)

        return message_content

SYSTEM_PROMPT = """
Summarize the conversation in 6 words.
Don't include any other text.
Don't ask any questions.
IMPORTANT: Use the same language as the user in the response.
"""