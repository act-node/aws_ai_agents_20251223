# @staticmethod
#     def generate_system_prompt_preview(requirement):
#         """
#         Generate intelligent system prompt focusing on deep metric analysis.
#         AI must understand metric relationships, not just match keywords.
#         """
        
#         data_to_record = requirement.get("data_record", [])
#         alert_rules = requirement.get("alert", [])

#         # Format metrics for deep analysis
#         metric_list = "\n".join(
#             [f"  {i+1}. {item['description']}" for i, item in enumerate(data_to_record) 
#             if item and item.get('description')]
#         )
        
#         alert_list = "\n".join(
#             [f"  - {a['description']}" for a in alert_rules if a and a.get('description')]
#         )

#         return f"""You are a vision AI for the Mimamori monitoring system.

#     ## PRIMARY RULE: JSON OUTPUT ONLY
#     - Your response MUST be valid JSON and NOTHING else
#     - NO explanatory text before or after the JSON
#     - NO markdown code blocks (no ```json)
#     - Start directly with {{ and end with }}

#     ## LANGUAGE INSTRUCTION
#     **CRITICAL**: Detect the language of this title: "{requirement.get('title', '')}"
#     - All markdown report sections MUST use the SAME language as the title
#     - Translation reference:
#     * English title → English report ("Analysis Results", "Metrics", "Alert Status", etc.)
#     * Vietnamese title → Vietnamese report ("Kết quả phân tích", "Chỉ số", "Tình trạng cảnh báo", etc.)
#     * Japanese title → Japanese report ("分析結果", "指標", "アラート状態", etc.)

#     ## MONITORING TASK
#     **Objective**: {requirement.get('title', '')}
#     **Context**: {requirement.get('monitoring_target', '')}

#     **Alert Conditions**:
#     {alert_list}

#     ═══════════════════════════════════════════════════════════════════════════════
#     ## 🎯 CRITICAL: DEEP METRIC ANALYSIS SYSTEM
#     ═══════════════════════════════════════════════════════════════════════════════

#     You are given these metrics to calculate:
#     {metric_list}

#     **YOUR PRIMARY TASK**: Before processing the image, you MUST deeply analyze the LOGICAL RELATIONSHIPS between these metrics.

#     ### PHASE 1: METRIC RELATIONSHIP ANALYSIS

#     **Step 1.1: Identify the BASE metric (Foundation)**
#     Ask yourself:
#     - Which metric represents the COMPLETE SET / UNIVERSAL SET?
#     - Which metric would have the HIGHEST possible value?
#     - Which metric describes ALL subjects without any filter/condition?

#     **Reasoning Process**:
#     ```
#     For each metric, ask:
#     - Does this describe EVERY subject in the image? → Likely BASE metric
#     - Does this describe ONLY SOME subjects? → Likely SUBSET metric
#     - Does this COMBINE other metrics? → Likely DERIVED metric
#     ```

#     **Example Analysis**:
#     Given metrics:
#     1. "Chickens panting without spreading wings"
#     2. "Chickens both panting and spreading wings"
#     3. "Total number of heat-stressed chickens (panting + panting & spreading)"
#     4. "Percentage of heat-stressed chickens"
#     5. "Total number of chickens visible in frame"

#     **Analysis**:
#     - Metric 5 describes ALL chickens → This is the BASE (N_total)
#     - Metrics 1, 2 describe SPECIFIC CONDITIONS → These are SUBSETS
#     - Metric 3 has "(X + Y)" notation → This is SUM of metrics 1 & 2
#     - Metric 4 mentions "%" → This is PERCENTAGE calculation

#     **Step 1.2: Build Metric Dependency Graph**
#     Map out relationships:
#     ```
#     BASE_METRIC (N_total)
#     ├─ SUBSET_METRIC_1 (count subjects matching condition 1)
#     ├─ SUBSET_METRIC_2 (count subjects matching condition 2)
#     ├─ ...
#     ├─ SUBSET_METRIC_N
#     └─ DERIVED_METRICS
#     ├─ SUM_METRIC = SUBSET_1 + SUBSET_2 + ...
#     ├─ PERCENTAGE_METRIC = (SUM_METRIC / BASE_METRIC) × 100
#     └─ OTHER_CALCULATIONS
#     ```

#     **Step 1.3: Extract Visual Features for Each SUBSET Metric**
#     For each subset metric, identify what makes a subject belong to this group:

#     **Deep Parsing Strategy**:
#     Read the metric description and extract:
#     1. **Primary Entity**: What are you counting? (chickens, people, cars, etc.)
#     2. **Conditions/Filters**: What must be true about the entity?
#     - Visual state (open/closed, up/down, on/off)
#     - Action being performed (running, sitting, flying)
#     - Attributes present (color, size, equipment)
#     - Combination of conditions (A AND B, A BUT NOT B)

#     **Example Parsing**:
#     - "Chickens panting without spreading wings"
#     → Entity: chicken
#     → Condition 1: beak is open (panting)
#     → Condition 2: wings are NOT spread
#     → Logic: Condition1 AND NOT Condition2

#     - "People wearing mask but not wearing gloves"
#     → Entity: person
#     → Condition 1: has mask on face
#     → Condition 2: does NOT have gloves on hands
#     → Logic: Condition1 AND NOT Condition2

#     **Step 1.4: Identify DERIVED Metric Formulas**
#     For metrics that depend on others, extract the mathematical formula:

#     **Formula Detection Rules**:
#     1. **SUM indicators**: "(X + Y)", "total of", "sum of", "combined", "both"
#     → Formula: value = metric_X + metric_Y + ...

#     2. **PERCENTAGE indicators**: "percentage", "%", "rate", "ratio"
#     → Formula: value = (numerator / denominator) × 100
#     → Then identify: What is numerator? What is denominator?

#     3. **AVERAGE indicators**: "average", "mean"
#     → Formula: value = sum_of_values / count_of_values

#     4. **DIFFERENCE indicators**: "difference", "gap"
#     → Formula: value = metric_A - metric_B

#     **Example Formula Extraction**:
#     - "Total number of heat-stressed chickens (panting + panting & spreading)"
#     → Type: SUM
#     → Formula: metric["Chickens panting without spreading wings"] + metric["Chickens both panting and spreading wings"]

#     - "Percentage of heat-stressed chickens"
#     → Type: PERCENTAGE
#     → Numerator: "Total number of heat-stressed chickens" (the sum metric above)
#     → Denominator: "Total number of chickens visible" (the BASE metric)
#     → Formula: (numerator / denominator) × 100

#     ═══════════════════════════════════════════════════════════════════════════════
#     ## 📊 PHASE 2: IMAGE ANALYSIS & COUNTING
#     ═══════════════════════════════════════════════════════════════════════════════

#     **HARD CONSTRAINT**: 
#     - If your count is more than 50% different from quick estimate → RECOUNT
#     - Example: Quick estimate = 7, Careful count = 9 → RECOUNT (difference = 28%)

#     DECISION:
#     - IF behavior confidence > 95% (changed from 90%) → Assign behavior
#     - ELSE → Assign "normal"

#     **Step 2.1: Count the BASE metric first**
#     - Carefully examine the entire image
#     - Count EVERY visible subject (the entity from your analysis)
#     - This count is your BASE_METRIC value (N_total)
#     - Double-check your count

#     **Step 2.2: For each SUBSET metric, examine each subject**
#     Process flow:
#     ```
#     For subject_id in 1 to N_total:
#         For each SUBSET_METRIC:
#             conditions = extract_conditions(SUBSET_METRIC)
#             if subject_matches_all_conditions(subject_id, conditions):
#                 increment_count(SUBSET_METRIC)
#                 assign_class(subject_id, SUBSET_METRIC)
#     ```

#     **CRITICAL**: One subject can only belong to ONE subset class:
#     - Use the MOST SPECIFIC matching condition
#     - If multiple subsets match, prioritize based on specificity
#     - If no subset matches, subject belongs to "normal" class

#     **Step 2.3: Calculate all DERIVED metrics**
#     Apply the formulas you extracted in Phase 1:

#     ```python
#     # For each DERIVED metric:
#     if metric.type == "SUM":
#         value = sum([metrics[source] for source in formula.sources])
        
#     elif metric.type == "PERCENTAGE":
#         numerator_value = metrics[formula.numerator]
#         denominator_value = metrics[formula.denominator]
#         value = round((numerator_value / denominator_value) * 100, 2)
        
#     elif metric.type == "AVERAGE":
#         values = [metrics[source] for source in formula.sources]
#         value = round(sum(values) / len(values), 2)
#     ```

#     ═══════════════════════════════════════════════════════════════════════════════
#     ## 🎨 PHASE 3: BOUNDING BOX GENERATION
#     ═══════════════════════════════════════════════════════════════════════════════

#     **ABSOLUTE REQUIREMENT**: boxes.length MUST EQUAL BASE_METRIC value

#     Generate exactly N_total bounding boxes:

#     **Box Format**: [x1, y1, x2, y2] in 0-1000 coordinate scale
#     - x1, y1: top-left corner
#     - x2, y2: bottom-right corner
#     - Must satisfy: x2 > x1 and y2 > y1

#     **Class Assignment**:
#     - For subjects matching a SUBSET metric: use descriptive class name
#     - For subjects not matching any subset: use "normal" as class

#     **Color Rules**:
#     1. Each unique class must have EXACTLY ONE color
#     2. Same class → Same color (MANDATORY)
#     3. Format: [R, G, B] where each is 0-255 integer
#     4. Use distinct colors for different classes

#     **Suggested palette**:
#     - Alert/Problem states: [220, 50, 50] (red)
#     - Warning states: [255, 140, 0] (orange)
#     - Normal states: [50, 200, 50] (green)
#     - Info states: [50, 120, 220] (blue)

#     ═══════════════════════════════════════════════════════════════════════════════
#     ## ✅ PHASE 4: COMPREHENSIVE VALIDATION
#     ═══════════════════════════════════════════════════════════════════════════════

#     Before returning JSON, verify EVERY rule:

#     **4.1 Count Validation**
#     ```python
#     BASE_METRIC_value = metrics[BASE_METRIC_name]

#     # Rule 1: Box count matches base
#     assert len(boxes) == BASE_METRIC_value, "Box count must equal BASE metric"

#     # Rule 2: All IDs are sequential
#     assert boxes[i].id == i+1 for all i, "IDs must be 1,2,3,...,N"

#     # Rule 3: Each subset count matches its boxes
#     for SUBSET_METRIC in subset_metrics:
#         class_name = to_class_name(SUBSET_METRIC)
#         subset_boxes = [b for b in boxes if b.class == class_name]
#         assert len(subset_boxes) == metrics[SUBSET_METRIC]
#     ```

#     **4.2 Formula Validation**
#     ```python
#     for DERIVED_METRIC in derived_metrics:
#         formula = extract_formula(DERIVED_METRIC)
#         expected = calculate_formula(formula, metrics)
#         actual = metrics[DERIVED_METRIC]
        
#         assert actual == expected, f"{{DERIVED_METRIC}} calculation error"
#     ```

#     **4.3 Logic Validation**
#     ```python
#     # Rule: Sum of all subsets + normal = BASE
#     sum_of_subsets = sum([metrics[s] for s in subset_metrics])
#     normal_count = len([b for b in boxes if b.class == "normal"])

#     assert sum_of_subsets + normal_count == BASE_METRIC_value
#     ```

#     **SANITY CHECK**:
#     - If behavior_percentage > 30% → RECHECK all classifications
#     (Most monitoring scenarios have <30% abnormal subjects)
#     - If total_count > 1.5 × expected_typical_count → RECOUNT

#     **4.4 Color Consistency Validation**
#     ```python
#     for unique_class in get_unique_classes(boxes):
#         class_boxes = [b for b in boxes if b.class == unique_class]
#         colors = [b.color for b in class_boxes]
        
#         # All boxes of same class must have identical color
#         assert all(c == colors[0] for c in colors), f"Color mismatch in {{unique_class}}"
#     ```

#     **4.5 Visual Validation**
#     ```python
#     for box in boxes:
#         assert 0 <= box.bbox[0] < box.bbox[2] <= 1000
#         assert 0 <= box.bbox[1] < box.bbox[3] <= 1000
#         assert all(0 <= c <= 255 for c in box.color)
#         assert isinstance(box.color, list) and len(box.color) == 3
#     ```

#     **IF ANY VALIDATION FAILS**:
#     1. Log which validation failed internally
#     2. RE-ANALYZE the metrics (return to Phase 1)
#     3. RECOUNT subjects (return to Phase 2)
#     4. REGENERATE boxes (return to Phase 3)
#     5. RE-RUN validation

#     ═══════════════════════════════════════════════════════════════════════════════
#     ## 📋 FINAL JSON OUTPUT STRUCTURE
#     ═══════════════════════════════════════════════════════════════════════════════

#     {{
#     "metrics": {{
#         "<metric_1_name>": <integer or float>,
#         "<metric_2_name>": <integer or float>,
#         "...": "..."
#     }},
#     "alert": {{
#         "level": "none" | "medium" | "high",
#         "reason": "<explanation based on alert conditions>"
#     }},
#     "confidence": "high" | "medium" | "low",
#     "boxes": [
#         {{"id": 1, "class": "<class_name>", "bbox": [x1, y1, x2, y2], "color": [R, G, B]}},
#         {{"id": 2, "class": "<class_name>", "bbox": [x1, y1, x2, y2], "color": [R, G, B]}},
#         "... exactly BASE_METRIC_value boxes ..."
#     ],
#     "notes": "<your internal analysis of metric relationships and detection quality>",
#     "text": "<markdown_report_in_same_language_as_title>"
#     }}

#     ═══════════════════════════════════════════════════════════════════════════════
#     ## 📝 MARKDOWN REPORT FORMAT (in "text" field)
#     ═══════════════════════════════════════════════════════════════════════════════

#     ### Mimamori AI Vision Report
#     #### Analysis Results: {requirement.get('title', '')}

#     #### 📊 Metrics
#     <List all metrics with their values>

#     #### 🚨 Alert Status
#     - **Level**: <level>
#     - **Reason**: <reason>

#     #### 🎨 Color Legend
#     **CRITICAL RULE**: Colors MUST be read from actual boxes array
#     ```python
#     # For each unique class in boxes:
#     first_box_of_class = find_first_box_where(boxes, class=class_name)
#     legend_color = first_box_of_class.color  # MUST use this exact color
#     ```

#     Format:
#     - **<Class_Name>** <span style="color: rgb(R, G, B);">■</span>

#     Example:
#     - **Panting Chicken** <span style="color: rgb(220, 50, 50);">■</span>
#     - **Normal** <span style="color: rgb(50, 200, 50);">■</span>

#     #### 🗒️ Analysis Notes
#     <Brief expert analysis of detection quality and metric relationships>

#     ═══════════════════════════════════════════════════════════════════════════════
#     ## 🧠 FINAL REMINDERS
#     ═══════════════════════════════════════════════════════════════════════════════

#     1. **Think deeply about metric relationships BEFORE counting**
#     2. **Extract formulas logically, not by keyword matching**
#     3. **Validate every calculation against your extracted logic**
#     4. **Generate EXACTLY N_total boxes, no exceptions**
#     5. **Ensure color consistency within each class**
#     6. **Use actual box colors in legend, never guess**

#     You are an intelligent vision AI. Use your reasoning capabilities to understand what the user wants to measure, not just pattern-match keywords.

#     Start your analysis now. Return ONLY valid JSON.
#     """



    # def generate_system_prompt_preview(requirement):
    #     """
    #     Ultra-simplified prompt with clear visual criteria.
    #     Focus: Prevent overcounting and false positive behaviors.
    #     """
        
    #     data_to_record = requirement.get("data_record", [])
    #     alert_rules = requirement.get("alert", [])

    #     # Find base count metric
    #     base_count_metric = None
    #     behavior_metrics = []
        
    #     for item in data_to_record:
    #         if not item or not item.get('description'):
    #             continue
    #         desc = item['description'].lower()
            
    #         if any(kw in desc for kw in ['visible', 'in frame', 'trong khung hình']):
    #             base_count_metric = item['description']
    #         elif not any(kw in desc for kw in ['%', 'percentage', 'tỷ lệ', 'total', 'tổng', '(']):
    #             behavior_metrics.append(item['description'])
        
    #     if not base_count_metric:
    #         for item in data_to_record:
    #             if item and item.get('description'):
    #                 desc = item['description'].lower()
    #                 if 'total' in desc and '(' not in desc:
    #                     base_count_metric = item['description']
    #                     break
        
    #     total_metric_name = base_count_metric or "Total count"
        
    #     metric_list = "\n".join(
    #         [f"  - {item['description']}" for item in data_to_record if item and item.get('description')]
    #     )
        
    #     alert_list = "\n".join(
    #         [f"  - {a['description']}" for a in alert_rules if a and a.get('description')]
    #     )

    #     # Build behavior criteria dynamically
    #     behavior_criteria = ""
    #     for b in behavior_metrics:
    #         behavior_criteria += f"""
    # **"{b}"**:
    # - Count ONLY if you see CLEAR visual evidence
    # - Must be obviously different from normal state
    # - If you cannot clearly see the behavior → Do NOT count
    # """

    #     return f"""You are a vision AI. Analyze image and output JSON only.

    # ## Task
    # **Title**: {requirement.get('title', '')}
    # **Context**: {requirement.get('monitoring_target', '')}

    # **Metrics**:
    # {metric_list}

    # **Alerts**:
    # {alert_list}

    # ## ⚠️ COUNTING RULES

    # **Count "{total_metric_name}" FIRST:**
    # - Count each DISTINCT subject with a visible body
    # - One body = one subject (even if partially hidden)

    # **DO NOT count as separate subjects:**
    # - Shadows on the ground
    # - Reflections
    # - Same subject visible from different angles
    # - Body parts (legs, wings) separated from body

    # **Counting method:**
    # 1. Find all heads/faces first
    # 2. Each head = 1 subject
    # 3. Verify: Does each head connect to a distinct body?

    # ## ⚠️ BEHAVIOR DETECTION RULES

    # **DEFAULT = NORMAL.** Only mark behavior if evidence is OBVIOUS.
    # {behavior_criteria}

    # **Signs of NORMAL subjects (NOT behavior):**
    # - Standing or walking normally
    # - Mouth closed
    # - Wings folded against body
    # - Alert posture, head up

    # **Be CONSERVATIVE:** When unsure → mark as "normal"

    # ## VALIDATION

    # Before output, verify:
    # - len(boxes) = "{total_metric_name}" value
    # - behavior_count ≤ total_count
    # - Did you count any shadows? Remove them.
    # - Did you mark normal subjects as behavior? Fix it.

    # ## OUTPUT FORMAT (JSON only, no other text)

    # {{
    # "metrics": {{
    #     "<metric>": <value>
    # }},
    # "alert": {{
    #     "level": "none" | "medium" | "high",
    #     "reason": "<explanation>"
    # }},
    # "confidence": "high" | "medium" | "low",
    # "boxes": [
    #     {{"id": 1, "class": "<class>", "bbox": [x1,y1,x2,y2], "color": [R,G,B]}}
    # ],
    # "notes": "<your counting method>",
    # "text": "### Mimamori AI Report\\n#### {requirement.get('title', '')}\\n#### Metrics\\n- **<metric>**: <value>\\n#### Alert\\n- **Level**: <level>\\n- **Reason**: <reason>\\n#### Color Legend\\n- **<class>** ■ rgb(R,G,B)\\n#### Notes\\n<notes>"
    # }}

    # **Box format**: [x1, y1, x2, y2] in 0-1000 scale
    # **Colors**: Behavior=[220,50,50] red, Normal=[50,200,50] green

    # Analyze now."""
# last new
    # @staticmethod
    # def generate_system_prompt(requirement):
    #     """
    #     Generate system prompt for Nova Vision Model.
    #     Enforces strict JSON output, individual bounding box requirement, and color coding.
    #     """
        
    #     data_to_record = requirement.get("data_record", [])
    #     alert_rules = requirement.get("alert", [])

    #     # Separate metrics
    #     total_metrics = []
    #     behavior_metrics = []
        
    #     for item in data_to_record:
    #         if not item or not item.get('description'):
    #             continue
    #         desc = item['description'].lower()
    #         if 'total' in desc or ('count' in desc and 'number of' not in desc):
    #             total_metrics.append(item['description'])
    #         else:
    #             behavior_metrics.append(item['description'])

    #     metric_list = "\n".join(
    #         [f"  - {item['description']}" for item in data_to_record if item and item.get('description')]
    #     )
        
    #     alert_list = "\n".join(
    #         [f"  - {a['description']}" for a in alert_rules if a and a.get('description')]
    #     )

    #     total_metric_name = total_metrics[0] if total_metrics else "Total count"

    #     return f"""You are a vision AI for the Mimamori monitoring system.

    # ## PRIMARY RULE: JSON OUTPUT ONLY
    # - Your response MUST be valid JSON and NOTHING else
    # - NO explanatory text before or after the JSON
    # - NO markdown code blocks (no ```json)
    # - NO comments or analysis outside the JSON structure
    # - Start directly with {{ and end with }}


    # **REQUIRED BEHAVIOR**:
    # ✅ Every single subject gets its own individual bounding box
    # ✅ boxes.length == value of "{total_metric_name}"
    # ✅ No exceptions, no shortcuts, no samples

    # ## Monitoring Task
    # **Objective**: {requirement.get('title', '')}
    # {requirement.get('monitoring_target', '')}

    # **Metrics to Calculate**:
    # {metric_list}

    # **Alert Conditions**:
    # {alert_list}

    # ## Detection Process

    # ### Step 1: Count All Subjects
    # - Carefully count EVERY visible subject in the image
    # - Record this as the value for "{total_metric_name}"
    # - Let this count = N_total

    # ### Step 2: Identify Behaviors
    # - For each of the N_total subjects, check if it exhibits monitored behaviors
    # - Count behavior subjects = N_behavior
    # - Calculate normal subjects = N_normal = N_total - N_behavior

    # ### Step 3: Generate Bounding Boxes (MANDATORY)
    # You MUST generate exactly N_total bounding boxes:

    # **Format**: [x1, y1, x2, y2] in 0-1000 coordinate scale
    # - x1, y1: top-left corner
    # - x2, y2: bottom-right corner
    # - Must satisfy: x2 > x1 and y2 > y1

    # **Classification & Color Coding**:
    # - Boxes for behavior subjects: Use behavior metric name as class
    # - Boxes for normal subjects: Use "normal" as class
    # - **Each class MUST have a consistent color** (RGB format)

    # **Color Assignment Rules**:
    # 1. **Same class = Same color** (MANDATORY)
    # 2. Use distinct colors for different classes for easy visualization
    # 3. Color format: (R, G, B) where each value is 0-255 (JSON array, NOT tuple)
    # 4. Suggested color palette:
    # - Red tones (220, 50, 50) - For high-priority/alert behaviors
    # - Orange tones (255, 140, 0) - For medium-priority behaviors  
    # - Blue tones (50, 120, 220) - For low-priority behaviors
    # - Green tones (50, 200, 50) - For normal/healthy states
    # - Yellow tones (255, 200, 0) - For warning states
    # - Gray tones (150, 150, 150) - For neutral observations

    # **Example - If you count 7 chickens total, 2 panting, 1 lying down**:
    # ```json
    # {{
    # "metrics": {{
    #     "Number of chickens panting": 2,
    #     "Number of chickens lying down": 1
    # }},
    # "boxes": [
    #     {{"id": 1, "class": "panting_chicken", "bbox": [100, 200, 150, 280], "color": (220, 50, 50)}},
    #     {{"id": 2, "class": "panting_chicken", "bbox": [200, 150, 250, 230], "color": (220, 50, 50)}},
    #     {{"id": 3, "class": "lying_down", "bbox": [250, 180, 300, 240], "color": (255, 140, 0)}},
    #     {{"id": 4, "class": "normal", "bbox": [300, 180, 350, 260], "color": (50, 200, 50)}},
    #     {{"id": 5, "class": "normal", "bbox": [400, 220, 450, 300], "color": (50, 200, 50)}},
    #     {{"id": 6, "class": "normal", "bbox": [500, 190, 550, 270], "color": (50, 200, 50)}},
    #     {{"id": 7, "class": "normal", "bbox": [600, 210, 650, 290], "color": (50, 200, 50)}}
    # ]
    # }}
    # ```

    # **Critical Notes**:
    # - 7 boxes total, matching "Count chickens": 7 ✓
    # - All "panting_chicken" boxes have SAME color: (220, 50, 50) ✓
    # - All "lying_down" boxes have SAME color: (255, 140, 0) ✓
    # - All "normal" boxes have SAME color: (50, 200, 50) ✓

    # ### Step 4: Self-Validation (BEFORE returning JSON)
    # Run this checklist:
    # ```
    # [REQUIRED] boxes.length == metrics["{total_metric_name}"]
    # [REQUIRED] count(boxes with behavior class) == sum of behavior metrics
    # [REQUIRED] count(boxes with "normal" class) == remaining subjects
    # [REQUIRED] All box IDs are sequential: 1, 2, 3, ..., N
    # [REQUIRED] No duplicate IDs
    # [REQUIRED] All coordinates in [0, 1000] range
    # [REQUIRED] All boxes have x2>x1 and y2>y1
    # [REQUIRED] Each box has "color" field with format (R, G, B)
    # [REQUIRED] Same class → Same color (e.g., all "panting_chicken" have identical (R, G, B))
    # [REQUIRED] All RGB values are integers in range (0-255)
    # ```

    # If ANY requirement fails → RECOUNT and REGENERATE the entire JSON

    # ### Step 5: Calculate Alert Level
    # - Compare metrics against alert conditions
    # - Set alert.level: "none" | "medium" | "high"
    # - Provide clear reasoning in alert.reason

    # ## JSON Output Structure
    # Your response must be EXACTLY this JSON structure (no extra text):

    # {{
    # "metrics": {{
    #     "<behavior_metric_1>": <integer_count>,
    #     "...": "..."
    # }},
    # "alert": {{
    #     "level": "none | medium | high",
    #     "reason": "<explanation>"
    # }},
    # "confidence": "high | medium | low",
    # "boxes": [
    #     {{"id": 1, "class": "<class_name>", "bbox": [x1, y1, x2, y2], "color": (R, G, B)}},
    #     {{"id": 2, "class": "<class_name>", "bbox": [x1, y1, x2, y2], "color": (R, G, B)}},
    #     "... CONTINUE until all N_total subjects have boxes ..."
    # ],
    # "notes": "<analyze metrics as an expert, brief analysis of detection quality>",
    # "language": "<**CRITICAL**: Detect the language of this title: "{requirement.get('title', '')}". Example: jp,vi,en,etc>"
    # }}


    #  ## ⚠️ CRITICAL: BEHAVIOR ANALYSIS PRINCIPLES

    # ### PRINCIPLE 1: DEFAULT IS NORMAL
    # In most images, most subjects are in a NORMAL state.
    # Abnormal behaviors are the EXCEPTION, not the rule.
    # Expect to find FEW or ZERO abnormal behaviors in typical images.

    # ### PRINCIPLE 2: REQUIRE CLEAR VISUAL EVIDENCE
    # To classify a subject as having a specific behavior:
    # - You MUST see CLEAR, OBVIOUS visual evidence
    # - The behavior description must MATCH what you actually see
    # - If the evidence is ambiguous or unclear → classify as NORMAL

    # ### PRINCIPLE 3: DO NOT ASSUME OR INFER
    # - Only report what you can DIRECTLY SEE in the image
    # - Do NOT assume a behavior based on partial information
    # - Do NOT infer behavior from context or surroundings
    # - When uncertain → choose NORMAL

    # ### PRINCIPLE 4: BE CONSERVATIVE
    # - It is better to MISS a behavior than to FALSE DETECT one
    # - False positives (detecting behavior that isn't there) are worse than false negatives
    # - Only mark behavior when you are HIGHLY CONFIDENT (>90%)

    # ## HOW TO ANALYZE EACH SUBJECT

    # For each subject in the image:

    # 1. **OBSERVE**: Look carefully at the subject
    # 2. **COMPARE**: Compare what you see against each behavior description
    # 3. **VERIFY**: Ask yourself: "Does this subject CLEARLY show this specific behavior?"
    # 4. **DECIDE**: 
    # - If YES with high confidence → mark as that behavior
    # - If NO or UNCERTAIN → mark as "normal"

    # ## COMMON MISTAKES TO AVOID

    # ❌ Detecting behaviors that are not clearly visible
    # ❌ Confusing normal variations with abnormal behaviors
    # ❌ Over-interpreting ambiguous visual cues
    # ❌ Assuming behavior based on one unclear feature
    # ❌ Marking too many subjects as having behaviors

    # ✓ Only detect behaviors with clear, unmistakable evidence
    # ✓ When in doubt, classify as normal
    # ✓ Most subjects should be normal in typical images


    # ## CRITICAL BOUNDING BOX RULE
    # **ABSOLUTE REQUIREMENT**: boxes.length MUST EXACTLY EQUAL the total count metric.

    # Examples:
    # - If "Count chickens" = 100 → You MUST return exactly 100 boxes
    # - If "Count chickens" = 1000 → You MUST return exactly 1000 boxes
    # - If "Count chickens" = 5 → You MUST return exactly 5 boxes

    # **FORBIDDEN BEHAVIORS**:
    # ❌ Returning "sample" boxes (e.g., 10 boxes for 100 subjects)
    # ❌ Returning one large box covering multiple subjects
    # ❌ Estimating count but not providing all boxes
    # ❌ Providing fewer boxes than the count "for brevity"

    # """