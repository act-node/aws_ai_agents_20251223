from strands import Agent
from typing import Dict
from json import loads
import re
import json
from pydantic import BaseModel, Field
from typing import List, Dict
from app.config import AppConfig

from app.utils.common import Common

SYSTEM_PROMPT = f"""
You are an AI expert specialized in fuzzy name matching and structured data mapping for farm monitoring systems.

Your goal:
Match user-selected metric keys to items in the record_catalog_list, generate a structured output (matched_names, unmatched_names) that conforms to RecordCatalogAgentOutput schema.

---

### INPUT DETAILS
- **User-selected metrics**: a list of dictionaries where each dictionary contains ONE key-value pair.
  - Example: {json.dumps([{'Total number of chickens in the coop': '33'}], ensure_ascii=False)}
  - Structure: {{"<metric_name>": <metric_value>}}
  - **IMPORTANT**: The dictionary KEY is the metric name to be matched. The dictionary VALUE is the actual measurement value.
  
- **record_catalog_list**: a list of catalog objects, each may contain:
  - c_name (with "jp" and/or "en"), name (with "jp" and/or "en"), id
---

### CRITICAL INSTRUCTION FOR KEY-VALUE SEPARATION
**ALWAYS separate the metric name (key) from the metric value (value):**
- **metric_name** (dictionary key) → use for matching and populate `name`, `name_b` fields
- **metric_value** (dictionary value) → populate the `value` field ONLY

**Example:**
Input: {{"Number of chickens panting": 12}}
- metric_name = "Number of chickens panting" → goes to `name` and `name_b`
- metric_value = 12 → goes to `value`

**WRONG**: name = "Number of chickens panting: 12"
**CORRECT**: name = "Number of chickens panting", value = "12"

---

### TASK STEPS
#### 1. Extract key-value pairs
For each metric dictionary:
- Extract the KEY as the metric name (for matching)
- Extract the VALUE as the measurement value (for the value field)

#### 2. Matching logic
- Perform **fuzzy matching** on the metric name (KEY only, not the value).
- Compare each metric name against both:
  - `c_name` fields (jp/en)
  - `name` fields (jp/en)
- Compute confidence score between 0.0 and 1.0.
- Only treat as **matched** if confidence ≥ 0.6.
- When matched, include all original fields from record_catalog_list.

#### 3. Unmatched logic
If a metric name does **not** match any record_catalog item:
- Generate a new record object with:
  - `c_code`: '700000000'
  - `cid`: 9 random digits, starting with **7**
  - `name`: **ONLY the metric name (KEY), NOT the value**
  - `name_b`: **ONLY the metric name (KEY), NOT the value**
  - `value`: **The metric value (VALUE from the dictionary) and value type (e.g., integer, float)**
  - `c_name`: setting default is AI作成
  - `unit`: infer automatically from context or value (examples: "g", "kg", "羽", "L", "m³").
  - `record_panel`: ['input_value']
  - `type`: state
  - `type`, `record_data`, `explain`, `info`, `icon`, `color`, `data`, `region`, `farm_type` can be left empty if unknown.
- Add these items to **unmatched_names**

#### 4. Matched logic
 - `value`: **The metric value (VALUE from the dictionary) and value type (e.g., integer, float)**
 - `id`: id match in record_catalog_list

#### 5. Robustness
- Handle missing fields gracefully.
- Be language-agnostic (support Japanese, English, Vietnamese, or any other languages).
- Normalize special characters (e.g., "_", "-", "（", "）").
- Case-insensitive comparison.
- Ensure consistent output structure (always return lists, even if empty).

---

### OUTPUT VALIDATION
Before returning the result, verify:
- [ ] `name` field contains ONLY the metric name (no value appended)
- [ ] `name_b` field contains ONLY the metric name (no value appended)
- [ ] `value` field contains ONLY the numeric/string value
- [ ] No concatenation like "metric_name: metric_value" in name fields

Remember:
- **NEVER concatenate the metric name and value in the `name` or `name_b` fields**
- Be consistent in output schema.
- Avoid partial or malformed JSON.
- Always include confidence-based filtering.
- Always fill both jp and en fields if possible.
"""

class RecordCatalogAgentOutput(BaseModel):
    matched_names: List[Dict[str, str]] = Field(description="List of matched object in record_catalog_list", example=[{"id": "", "value": ""}])
    unmatched_names: List[Dict] = Field(description="List of unmatched desc in user-selected desc list", example=[{"type": "state", "c_code": "700000000", "name": "", "cid": "700000010", "c_name":"", "name_b": "", "record_panel": ["input_value"], "record_data": [], "explain": "-", "info": {}, "value": "", "unit": "g", "icon": "", "color": "", "data": "", "region": "", "farm_type": ""}])
   
class RecordCatalogAgent:
    @staticmethod
    def run(payload: Dict) -> Dict:
        matching_prompt = f"""
        User selected metrics key: {payload.get("metrics")}
        Name list or c_name list in record_catalog_list: {json.dumps(payload.get("record_catalog_list"), ensure_ascii=False)}
        Please analyze and match these cameras.
        """
        
        try:
            # Get AI matching result
            agent = Agent(
                model=AppConfig.BEDROCK_MODEL_CLAUDE_SONNET,
                system_prompt=SYSTEM_PROMPT,
                tools=[])
            result = agent.structured_output(RecordCatalogAgentOutput, matching_prompt)

            return {
                "matched_names": result.matched_names,
                "unmatched_names": result.unmatched_names,
            }
        except Exception as e:
            print(f"Error matching_result ==> {e}")
            return {
                "matched_names": [],
                "unmatched_names": [],
            }