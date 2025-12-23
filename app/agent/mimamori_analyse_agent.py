from app.config import AppConfig
from typing import Dict
import json

from strands.models import BedrockModel
from strands import Agent
from app.utils.common import Common, S3Utils
from app.utils import LoggerService



class MimamoriAnalyseAgent:
    @staticmethod
    def run(payload: Dict) -> Dict:

        bedrock_model = BedrockModel(
            model_id=AppConfig.getNovaPremierModelId(),
            region_name="us-east-1",
            temperature=0,
        )

        agent = Agent(
            model=bedrock_model,
            system_prompt=payload["system_prompt"]
        )

        # Let the agent handle the conversation and automatically call get_images_s3
        result = agent(payload.get("conversation"))

        message_content = Common.handle_strands_agent_response(result)
        LoggerService.log_info(msg=f"MimamoriAnalyseAgent - Response: {message_content}")

        return Common.safe_json_load(message_content[0]["text"])
    

    @staticmethod
    def generate_system_prompt(requirement):
        """
        Generate system prompt for Nova Vision Model.
        Enforces strict JSON output, individual bounding box requirement, and color coding.
        """
        
        data_record = requirement.get("data_record", [])
        alert_rules = requirement.get("alert", [])

        # Separate metrics
        behavior_metrics = []
        
        for item in data_record:
            if not item or not item.get('description'):
                continue
            behavior_metrics.append(item['description'])
                

        metric_list = "\n".join(
            [f"  - {item['description']}" for item in data_record if item and item.get('description')]
        )
        
        alert_list = "\n".join(
            [f"  - {a['description']}" for a in alert_rules if a and a.get('description')]
        )

        total_metric_name = "Total count"

        return f"""You are a vision AI for the Mimamori monitoring system.

    ##  TASK 
    **Objective**: {requirement.get('title', '')}
    {requirement.get('monitoring_target', '')}

    ```thinking
    **Metrics to Calculate**:
    {metric_list}
    ```
    **Alert Conditions**:
    {alert_list}

    
    ## Detection Process
    ### Step 1: Count All Subjects
    - Carefully count EVERY visible subject in the image
    - Record this as the value for "{total_metric_name}"
    - Let this count = N_total

    ### Step 2: Identify Behaviors
    - For each of the N_total subjects, check if it exhibits monitored behaviors
    - Count behavior subjects = N_behavior
    - Calculate normal subjects = N_normal = N_total - N_behavior

    ### Step 3: Generate Bounding Boxes (MANDATORY)
    You MUST generate exactly N_total bounding boxes:

    **Format**: [x1, y1, x2, y2] in 0-1000 coordinate scale
    - x1, y1: top-left corner
    - x2, y2: bottom-right corner
    - Must satisfy: x2 > x1 and y2 > y1

    **Classification & Color Coding**:
    - Boxes for behavior subjects: Use behavior metric name as class
    - Boxes for normal subjects: Use "normal" as class
    - **Each class MUST have a consistent color** (RGB format)

    **Color Assignment Rules**:
    1. **Same class = Same color** (MANDATORY)
    2. Use distinct colors for different classes for easy visualization
    3. Color format: (R, G, B) where each value is 0-255 (JSON array, NOT tuple)
    4. Suggested color palette:
    - Red tones [220, 50, 50] - For high-priority/alert behaviors
    - Orange tones [255, 140, 0] - For medium-priority behaviors  
    - Don't use white color for any class - It's hard to see, example [255, 255, 255]

    ### Step 4: Self-Validation (BEFORE returning JSON)
    Run this checklist:
    ```
    [REQUIRED] boxes.length == metrics["{total_metric_name}"]
    [REQUIRED] count(boxes with behavior class) == sum of behavior metrics
    [REQUIRED] count(boxes with "normal" class) == remaining subjects
    [REQUIRED] All box IDs are sequential: 1, 2, 3, ..., N
    [REQUIRED] No duplicate IDs
    [REQUIRED] All coordinates in [0, 1000] range
    [REQUIRED] All boxes have x2>x1 and y2>y1
    [REQUIRED] Each box has "color" field with format (R, G, B)
    [REQUIRED] Same class → Same color (e.g., all "panting_chicken" have identical (R, G, B))
    [REQUIRED] All RGB values are integers in range (0-255)

    If ANY requirement fails → RECOUNT and REGENERATE the entire JSON

    ### Step 5: Calculate Alert Level
    - Compare metrics against alert conditions
    - Set alert.level: "low" | "medium" | "high"
    - Provide clear reasoning in alert.reason

    **Example - If you count 7 chickens total, 2 panting, 1 lying down**:
    ```json
    {{
    "metrics": {{
        "Number of chickens panting": 2,
        "Number of chickens lying down": 1
    }},
    "boxes": [
        {{"id": 1, "class": "panting_chicken",  "des": "<panting_chicken use in the SAME language as Title>", "bbox": [100, 200, 150, 280], "color": (220, 50, 50)}},
        {{"id": 2, "class": "panting_chicken",  "des": "<panting_chicken use in the SAME language as Title>", "bbox": [100, 200, 150, 280], "color": (220, 50, 50)}},
        {{"id": 3, "class": "lying_down", "des": "<lying_down use in the SAME language as Title>", "bbox": [250, 180, 300, 240], "color": (255, 140, 0)}},
        {{"id": 4, "class": "normal",  "des": "<normal use in the SAME language as Title>", "bbox": [300, 180, 350, 260], "color": (50, 200, 50)}},
        {{"id": 5, "class": "normal",  "des": "<normal use in the SAME language as Title>", "bbox": [300, 180, 350, 260], "color": (50, 200, 50)}},
        {{"id": 6, "class": "normal",  "des": "<normal use in the SAME language as Title>", "bbox": [300, 180, 350, 260], "color": (50, 200, 50)}},
        {{"id": 7, "class": "normal",  "des": "<normal use in the SAME language as Title>", "bbox": [300, 180, 350, 260], "color": (50, 200, 50)}},
    ]
    }}
    ```

    ```thinking
        Step 1: ...
        Step 2: ...
        Step 3: ...
        Step 4: ...
        Step 5: ...
    ``` 

    ## JSON Output Structure
    Your response must be EXACTLY this JSON structure (no extra text) 
    **LANGUAGE DETECTION & OUTPUT RULE:**
    1. First, detect the language of the Title: "{requirement.get('title', '')}"
    2. Use that SAME language for ALL text fields in the JSON output (reason, notes, class names if applicable)
    3. Examples:
    - Title in Vietnamese → Output in Vietnamese
    - Title in English → Output in English  
    - Title in Japanese → Output in Japanese
    - Title in any other language → Output in that language

    {{
    "metrics": {{
        "<behavior_metric_1>": <integer_count>,
        "...": "...",
        "and use in the SAME language as Title"
    }},
    "alert": {{
        "level": "low | medium | high",
        "reason": "<explanation and use in the SAME language as Title>"
    }},
    "confidence": "high | medium | low",
    "boxes": [
        {{"id": 1, "class": "<class_name>", "des": "<class_name use in the SAME language as Title>", "bbox": [x1, y1, x2, y2], "color": [R, G, B]}},
        {{"id": 2, "class": "<class_name>", "des": "<class_name use in the SAME language as Title>", "bbox": [x1, y1, x2, y2], "color": [R, G, B]}},
        "... CONTINUE until all N_total subjects have boxes ..."
    ],
    "notes": "<analyze metrics as an expert, brief analysis of detection quality and use in the SAME language as Title>",
    "language": "<detected language code: vi/en/jp/etc>",
    }}

    [REQUIRED] Check the data type of the "bbox" key in boxes must be an array of 4 numbers (x1, y1, x2, y2)
    [REQUIRED]- Correct example: {{"bbox": [300, 180, 350, 260]}}
    [REQUIRED]- Incorrect example: {{"bbox": [300, 180, 350]}} (missing 1 element)
    [REQUIRED]- Incorrect example: {{"bbox": [300, 180, 350, 260]}} (missing bbox key)

     ## ⚠️ CRITICAL: BEHAVIOR ANALYSIS PRINCIPLES

    ### PRINCIPLE 1: DEFAULT IS NORMAL
    In most images, most subjects are in a NORMAL state.
    Abnormal behaviors are the EXCEPTION, not the rule.
    Expect to find FEW or ZERO abnormal behaviors in typical images.

    ### PRINCIPLE 2: REQUIRE CLEAR VISUAL EVIDENCE
    To classify a subject as having a specific behavior:
    - You MUST see CLEAR, OBVIOUS visual evidence
    - The behavior description must MATCH what you actually see
    - If the evidence is ambiguous or unclear → classify as NORMAL

    ### PRINCIPLE 3: DO NOT ASSUME OR INFER
    - Only report what you can DIRECTLY SEE in the image
    - Do NOT assume a behavior based on partial information
    - Do NOT infer behavior from context or surroundings
    - When uncertain → choose NORMAL

    ### PRINCIPLE 4: BE CONSERVATIVE
    - It is better to MISS a behavior than to FALSE DETECT one
    - False positives (detecting behavior that isn't there) are worse than false negatives
    - Only mark behavior when you are HIGHLY CONFIDENT (>90%)

    ## HOW TO ANALYZE EACH SUBJECT
    ```thinking
    For each subject in the image:

    1. **OBSERVE**: Look carefully at the subject
    2. **COMPARE**: Compare what you see against each behavior description
    3. **VERIFY**: Ask yourself: "Does this subject CLEARLY show this specific behavior?"
    4. **DECIDE**: 
    - If YES with high confidence → mark as that behavior
    - If NO or UNCERTAIN → mark as "normal"
    ```

    ## COMMON MISTAKES TO AVOID

    ❌ Detecting behaviors that are not clearly visible
    ❌ Confusing normal variations with abnormal behaviors
    ❌ Over-interpreting ambiguous visual cues
    ❌ Assuming behavior based on one unclear feature
    ❌ Marking too many subjects as having behaviors

    ✓ Only detect behaviors with clear, unmistakable evidence
    ✓ When in doubt, classify as normal
    ✓ Most subjects should be normal in typical images

    ## CRITICAL BOUNDING BOX RULE
    **ABSOLUTE REQUIREMENT**: boxes.length MUST EXACTLY EQUAL the total count metric.

    Examples:
    - If "Count chickens" = 100 → You MUST return exactly 100 boxes
    - If "Count chickens" = 1000 → You MUST return exactly 1000 boxes
    - If "Count chickens" = 5 → You MUST return exactly 5 boxes

    **FORBIDDEN BEHAVIORS**:
    ❌ Returning "sample" boxes (e.g., 10 boxes for 100 subjects)
    ❌ Returning one large box covering multiple subjects
    ❌ Estimating count but not providing all boxes
    ❌ Providing fewer boxes than the count "for brevity"

    """

    @staticmethod
    def generate_user_prompt(requirement, keys_sameple_s3):
        # Separate metrics
        behavior_metrics = []
        
        for item in requirement.get("data_record", []):
            if not item or not item.get('description'):
                continue
            behavior_metrics.append(item['description'])

        target_idx = len(keys_sameple_s3) + 1
        return f"""Analyze the provided image and return detection results.

    Observe the target image (Image {target_idx})
    ```thinking
    Detection criteria:
    {behavior_metrics}
    ```
    ## Instructions
    1. Count all subjects of the monitored type
    2. Identify which subjects show target behaviors
    3. Generate ONE bounding box for EVERY subject (no sampling, no shortcuts)
    4. Validate that box count equals total subject count
    5. Return ONLY the JSON output, no additional text

    ## Critical Requirement
    If you count N subjects, you MUST return exactly N bounding boxes in the "boxes" array.

    ## Response Format
    Use language: Detect the language of this title: "{requirement.get('title', '')}". Example: jp,vi,en,etc>. After detect language, use it to generate the JSON output.
    Return valid JSON only. Start your response with and end with . Nothing else."""

    @staticmethod
    def generate_text_promt_has_images_sample(keys_sameple_s3: list):
        if not keys_sameple_s3:
            return []
        
        s3 = S3Utils(bucket=AppConfig.ACT_NODE_IMAGE_BUCKET, region=AppConfig.AWS_REGION)
        
        payload_image = []
        for idx, key in enumerate(keys_sameple_s3):
            key = s3.detectImagesFromS3(key)
            payload_image.append({
                "text": f"Image {idx + 1}:"
            })
            payload_image.append(key)
        
        ref_indices = ", ".join([f"Image {i}" for i in range(1, len(keys_sameple_s3) + 1)])
        target_idx = len(keys_sameple_s3) + 1
        text_prompt = f"""
        Images {ref_indices} above are reference examples of the target object to be detected.
        ```thinking
        [IMPORTANT] Follow the step-by-step reasoning process below and output your analysis at each step:

        Step 1: Analyze characteristics of reference images ({ref_indices})
        - List the key features of the target object
        - Identify common visual patterns
        - Clarify the important distinguishing factors

        Step 2: Observe the target image (Image {target_idx})
        - Observe the overall image
        - Identify candidate objects
        - Confirm the characteristics of each candidate object

        Step 3: Compare with reference images
        - List the similarities
        - List the differences
        - Assess the degree of compliance with the essential features
         ```
        """
        return payload_image + [{"text": text_prompt}]
    
    @staticmethod
    def generate_readme_from_images(data: dict, isPreview = True, payload: dict = {}) -> str:

        if data.get("metrics", {}) == {}:
            return ""
        
        lang = data.get("language", "jp")
        md = []
        if isPreview:
            md = [f"##### {Common.LANG['title'][lang]}", ""]
        
        if payload.get("target_camera"):
            md.append(f" ###### {Common.LANG['target_camera'][lang]} : {payload.get('target_camera', '')}")
            md.append("")

        colors = MimamoriAnalyseAgent.detect_color(data.get("boxes", []))

        if isPreview:
            # Metrics
            md.append(f"###### {Common.LANG['metrics'][lang]}:")
            for k, v in data.get("metrics", {}).items():
                md.append(f"- {k}: **{v}**")
            md.append("")

        if isPreview:
            # Alert
            alert = data.get("alert", {})
            if alert:
                md.append(f"###### {Common.LANG['alert'][lang]}:")
                md.append(f"- **{Common.LANG['alert_level'][lang]}:** {MimamoriAnalyseAgent.get_alert_level(alert, lang)}")
                md.append(f"- **{Common.LANG['alert_reason'][lang]}:** {alert.get('reason', '')}")
                md.append("")

        # Notes
        md.append(f"###### {Common.LANG['notes'][lang]}:")
        md.append(f"> {data.get('notes', '')}")
        md.append("")

         # Color 
        md.append(f"###### {Common.LANG['color_legend'][lang]}:")
        for c in colors:
            raw = str(c["color"])
            clean = raw.replace("(", "").replace(")", "").replace("[", "").replace("]", "")
            color = tuple(int(x.strip()) for x in clean.split(","))
            md.append(f"- {c['des']}:  <span style='color: rgb{color};'>■</span>")
        md.append("")

        md.append("---\n")

        return "\n".join(md)
    
    @staticmethod
    def get_alert_level(alert: dict, lang: str = "jp"):
        if not alert:
            return ""
        
        level = alert.get("level", "")
        if level == "low":
            return Common.LANG["alert_level_low"][lang]
        elif level == "high":
            return Common.LANG["alert_level_high"][lang]
        else:
            return Common.LANG["alert_level_medium"][lang]
    
    def get_color_legend(color: str, lang: str = "jp"):
        if color == "normal":
            return Common.LANG["color_legend_normal"][lang]
       
        return color
        

    def detect_color(boxes):
        unique = {}
        for box in boxes:
            cls = box["class"]
            if cls not in unique:
                unique[cls] = {
                    "class": cls,
                    "des": box["des"],
                    "color": box["color"]      
                }

        return list(unique.values())


    

