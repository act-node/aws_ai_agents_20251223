from decimal import Decimal

import uuid
import cv2
import base64
import numpy as np
import os
import json
import re
import random
import io
from datetime import datetime
from .s3 import S3Utils

class Common:
    def __init__(self):
        pass
    
    @staticmethod
    def handle_strands_agent_response(response):
        message = Common.extract_message_from_agent_result(response)
        message_content = Common.extract_content_from_message(message)

        return message_content
    
    @staticmethod
    def convert_decimals_to_native(obj):
        """
        Recursively convert Decimal objects to native Python types (int/float)
        to make the object JSON serializable.
        """
        if isinstance(obj, Decimal):
            # Convert Decimal to int if it's a whole number, otherwise to float
            if obj % 1 == 0:
                return int(obj)
            else:
                return float(obj)
        elif isinstance(obj, dict):
            return {key: Common.convert_decimals_to_native(value) for key, value in obj.items()}
        elif isinstance(obj, list):
            return [Common.convert_decimals_to_native(item) for item in obj]
        else:
            return obj

    @staticmethod
    def convert_float_to_decimal(obj):
        if isinstance(obj, float):
            return Decimal(str(obj))
        elif isinstance(obj, list):
            return [Common.convert_float_to_decimal(i) for i in obj]
        elif isinstance(obj, dict):
            return {k: Common.convert_float_to_decimal(v) for k, v in obj.items()}
        return obj
    
    @staticmethod
    def extract_message_from_agent_result(agent_result):
        """Extract message content from AgentResult object"""
        if hasattr(agent_result, 'output'):
            return agent_result.output
        elif hasattr(agent_result, 'message'):
            return agent_result.message
        else:
            return agent_result

    @staticmethod
    def extract_content_from_message(message):
        """Extract content from message object"""
        if hasattr(message, 'content'):
            return message.content
        elif isinstance(message, dict) and 'content' in message:
            return message['content']
        else:
            return message

    @staticmethod
    def draw_boxes_from_base64(base64_str, image_data, save_path):
        img_bytes = base64.b64decode(base64_str)
        nparr = np.frombuffer(img_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        h, w = img.shape[:2]

        for box in image_data.get("boxes", []):
            x1, y1, x2, y2 = box.get("bbox", [0, 0, 0, 0])
            # 🔹 Nếu Nova trả về toạ độ trong khoảng 0–1000 → quy đổi
            if max(x1, y1, x2, y2) <= 1000:
                x1 = int(x1 / 1000 * w)
                x2 = int(x2 / 1000 * w)
                y1 = int(y1 / 1000 * h)
                y2 = int(y2 / 1000 * h)

            color = (0, 0, 255) if box.get("class") == "normal" else (0, 255, 0)
            cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
            cv2.putText(img, box.get("class", ""), (x1, max(15, y1 - 10)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        if not os.path.splitext(save_path)[1]:
            save_path += ".jpg"
        cv2.imwrite(save_path, img)
        print(f"✅ Saved corrected image to {save_path}")

    @staticmethod
    def safe_json_load(json_string: str):
        """
        Clean and safely parse slightly malformed JSON text (from AI model output).

        - Removes markdown formatting (```json ... ```)
        - Normalizes brackets and whitespace
        - Fixes some minor trailing commas
        - Returns parsed dict/list or empty {} if fails
        """
        try:
            # 🧹 Remove markdown wrapper and trim
            json_string = re.sub(r"^```json", "", json_string, flags=re.IGNORECASE)
            json_string = re.sub(r"```$", "", json_string).strip()

            # 🔤 Normalize whitespace and brackets
            json_string = re.sub(r"\s+", " ", json_string)
            json_string = json_string.replace("(", "[").replace(")", "]")

            # 🪄 Fix simple trailing commas
            json_string = re.sub(r",\s*([\]}])", r"\1", json_string)

            # 🧮 Try parsing
            return json.loads(json_string)

        except json.JSONDecodeError as e:
            print(f"[safe_json_load] JSON decode error: {e}")
            # Try to recover part that looks like valid JSON
            match = re.search(r"\{.*\}\s*$", json_string)
            if match:
                try:
                    return json.loads(match.group(0))
                except Exception:
                    pass
            return {}

    def draw_boxes_and_upload_to_s3(base64_str, image_data, bucket_name, s3_prefix="annotated"):
        """
        Draw bounding boxes directly on the image (from base64) and upload straight to S3.
        No local file is saved.
        Returns the public URL of the annotated image.
        """
        # --- Decode base64 về numpy array ---
        img_bytes = base64.b64decode(base64_str)
        nparr = np.frombuffer(img_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if img is None:
            raise ValueError("❌ Failed to decode image from base64")

        h, w = img.shape[:2]

        # --- Vẽ bounding boxes ---
        for box in image_data.get("boxes", []):
            x1, y1, x2, y2 = box.get("bbox", [0, 0, 0, 0])

            # Nếu AI trả về toạ độ 0–1000 → scale theo kích thước ảnh thật
            if max(x1, y1, x2, y2) <= 1000:
                x1 = int(x1 / 1000 * w)
                x2 = int(x2 / 1000 * w)
                y1 = int(y1 / 1000 * h)
                y2 = int(y2 / 1000 * h)
            
            # color = Common._get_color_for_class(box.get("class"))
            raw = str(box.get("color"))
            clean = raw.replace("(", "").replace(")", "").replace("[", "").replace("]", "")
            color = tuple(int(x.strip()) for x in clean.split(","))
            color = color[::-1] # RGB → BGR

            cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
            cv2.putText(
                img, 
                " ", 
                (x1, max(15, y1 - 10)), 
                cv2.FONT_HERSHEY_SIMPLEX, 
                0.6, 
                color, 
                2
            )

        # --- Encode ảnh sau khi vẽ thành JPEG bytes ---
        success, buffer = cv2.imencode(".jpg", img)
        if not success:
            raise RuntimeError("❌ Failed to encode image as JPEG")

        img_stream = io.BytesIO(buffer.tobytes())

        now_str = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
        object_key = f"{s3_prefix}/{now_str}"

        file_url = S3Utils.upload_file_obj(img_stream, bucket_name, object_key)

        return (now_str, file_url)
    
    preferred_colors = [
        (200, 30, 30),   # Đỏ đậm
        (30, 60, 200),   # Xanh nước biển đậm
    ]

    class_colors = {}
    @staticmethod
    def _get_color_for_class(class_name):
        # If the class already has a color, reuse it
        if class_name in Common.class_colors:
            return Common.class_colors[class_name]

        # If there are still preferred colors, use them in order
        if Common.preferred_colors:
            color = Common.preferred_colors.pop(0)
        else:
            # Random darker color (avoid light colors)
            color = (
                random.randint(50, 255),
                random.randint(50, 255),
                random.randint(50, 255)
            )

        # Save it for next time
        Common.class_colors[class_name] = color
        return color

    
    LANG = {
        "title": {
            "en": "Mimamori AI Vision Report",
            "jp": "ミマモリAIビジョンレポート",
            "vi": "Báo cáo giám sát AI Mimamori"
        },
        "metrics": {
            "en": "Metrics",
            "jp": "指標",
            "vi": "Chỉ số"
        },
        "alert": {
            "en": "Alert",
            "jp": "アラート",
            "vi": "Cảnh báo"
        },
        "alert_level": {
            "en": "Level",
            "jp": "レベル",
            "vi": "Mức độ"
        },
        "alert_reason": {
            "en": "Reason",
            "jp": "理由",
            "vi": "Lý do"
        },
        "notes": {
            "en": "Notes",
            "jp": "ノート",
            "vi": "Ghi chú"
        },
        "color_legend": {
            "en": "Color Legend",
            "jp": "色凡例",
            "vi": "Chú giải màu"
        },
        "target_camera": {
            "en": "Camera",
            "jp": "対象となるカメラ",
            "vi": "Camera"
        },
        "alert_level_low": {
            "en": "Low",
            "jp": "低",
            "vi": "Thấp"
        },
        "alert_level_medium": {
            "en": "Medium",
            "jp": "中",
            "vi": "Trung bình"
        },
        "alert_level_high": {
            "en": "High",
            "jp": "高",
            "vi": "Cao"
        },

    }

    @staticmethod
    def generate_id(prefix: str = None):
        if prefix:
            return f"{prefix}#{uuid.uuid4()}"
        else:
            return uuid.uuid4()
