import os
import io
import boto3
import base64
import logging
from botocore.exceptions import ClientError

import io, base64
from PIL import Image

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

from app.config import AppConfig

class S3Utils:
    def __init__(self, bucket: str = AppConfig.ACT_NODE_AI_AGENT_CONVERSATION_BUCKET, region: str = AppConfig.AWS_REGION):
        self.bucket = bucket
        self.region = region
        self.client = boto3.client("s3", region_name=self.region)

    # === DOWNLOAD ===========================================================
    def get_file_s3(self, key: str):
        """Download file from S3 and return base64 + format (jpg/png/webp/...)"""
        print("key_get_file_s3", key)
        try:
            obj = self.client.get_object(Bucket=self.bucket, Key=key)
            raw = obj["Body"].read()
            # encoded = self.prepare_image_for_bedrock(raw)

            # Get ContentType from metadata
            format_name = self.detect_image_format(raw)

            # logger.info(f"✅ Got file {key} ({len(encoded)} bytes, {format_name})")
            return {
                "status": True,
                "key": key,
                "format": format_name,
                "data": raw
            }

        except ClientError as e:
            logger.error(f"❌ S3 get_object failed: {e}")
            return {"status": False, "error": str(e)}

     # === DOWNLOAD ===========================================================
    def get_file(self, key: str):
        """Download file from S3 and return data + format (jpg/png/webp/...)"""
        try:
            obj = self.client.get_object(Bucket=self.bucket, Key=key)
            raw = obj["Body"].read()
            format_name = self.detect_image_format(raw)

            return {
                "ok": True,
                "key": key,
                "format": format_name,
                "data": raw
            }

        except ClientError as e:
            logger.error(f"❌ S3 get_object failed: {e}")
            return {"ok": False, "error": str(e)}

    def generate_presigned_url(self, key: str, expires_in: int = 3600):
        """Generate temporary access URL"""
        try:
            url = self.client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.bucket, "Key": key},
                ExpiresIn=expires_in
            )
            logger.info(f"✅ Generated presigned URL for {key}")
            return {"ok": True, "url": url}
        except Exception as e:
            logger.error(f"❌ Presigned URL failed: {e}")
            return {"ok": False, "error": str(e)}

    def prepare_image_for_bedrock(self, image_bytes, max_width=1024, max_kb=950):
        # 1️⃣ Read image
        img = Image.open(io.BytesIO(image_bytes))

        # 2️⃣ Resize maintaining aspect ratio
        w, h = img.size
        if w > max_width:
            ratio = max_width / w
            img = img.resize((int(w * ratio), int(h * ratio)))
            print(f"✅ Resized to {img.size}")

        # 3️⃣ Compress image (decrease quality until < max_kb)
        buf = io.BytesIO()
        quality = 85
        while True:
            buf.seek(0)
            buf.truncate(0)
            img.save(buf, format="JPEG", quality=quality)
            size_kb = len(buf.getvalue()) / 1024
            if size_kb <= max_kb or quality <= 40:
                break
            quality -= 5

        print(f"✅ Final size: {size_kb:.1f} KB (quality={quality})")

        # 4️⃣ Encode to base64
        encoded = base64.b64encode(buf.getvalue()).decode("utf-8")
        return encoded

    def detect_image_format(self, image_bytes: bytes) -> str:
        try:
            img = Image.open(io.BytesIO(image_bytes))
            fmt = img.format.lower()
            return fmt
        except Exception as e:
            print(f"⚠️ Cannot detect image format: {e}")
            return "jpeg222"
    
    def detectImagesFromS3(self, key):
        print("key", key)
        res = self.get_file_s3(key)
        if res["status"] is True:
            return {
                "image": {
                    "format": res["format"],
                    "source": {
                        "bytes": res["data"]
                    }
                }
            }

        return None

    def save_image_from_s3(self, key: str, output_path: str = None):
        """
        Download image from S3 and save it locally.
        If output_path is not given, auto-generate file name from key.
        """
        try:
            # 1️⃣ Lấy dữ liệu ảnh từ S3
            result = self.get_file(key)
            print("1")
            if not result["ok"]:
                return {"ok": False, "error": result["error"]}
            

            img_bytes = result["data"]
            fmt = result["format"]
            print("2")
            # 2️⃣ Đọc ảnh bằng PIL
            img = Image.open(io.BytesIO(img_bytes))
            print("3")

            # 3️⃣ Xác định đường dẫn lưu
            if not output_path:
                filename = os.path.basename(key)
                output_path = os.path.join(os.getcwd(), filename)
            
            print("4")

            # 4️⃣ Tạo thư mục nếu chưa có
            os.makedirs(os.path.dirname(output_path), exist_ok=True)

            # 5️⃣ Lưu ảnh
            img.save(output_path, format=img.format or fmt.upper())

            logger.info(f"✅ Saved image from S3 key '{key}' to '{output_path}'")
            return {"ok": True, "path": output_path, "format": fmt}

        except Exception as e:
            logger.error(f"❌ Failed to save image from S3: {e}")
            return {"ok": False, "error": str(e)}

    def get_latest_image_key(self, key: str, num_images: int = 1):
        """Get latest images from S3 folder"""
        try:
            # 1️⃣ Lấy danh sách file trong folder
            paginator = self.client.get_paginator("list_objects_v2")
            pages = paginator.paginate(
                Bucket=self.bucket,
                Prefix=key,
                PaginationConfig={"PageSize": 1000}
            )
            
            items = []
            for page in pages:
                for obj in (page.get("Contents") or []):
                    key_lower = obj["Key"].lower()
                    if key_lower.endswith((".jpg", ".jpeg", ".png", ".webp")):
                        items.append({
                            "key": obj["Key"],
                            "name": obj["Key"].split("/")[-1],
                            "last_modified": obj["LastModified"],
                            "size": obj["Size"],
                        })
            
            # 2️⃣ Sắp xếp theo thời gian sửa đổi
            items.sort(key=lambda x: x["last_modified"], reverse=True)
            latest = items[:max(0, num_images)]

            print("latest",latest)
            return [item["key"] for item in latest]

        except Exception as e:
            logger.error(f"❌ Failed to get latest images from S3: {e}")
            return {"ok": False, "error": str(e)}

    def list_images_in_time_range(self, prefix: str, from_time, to_time):
        try:
            paginator = self.client.get_paginator("list_objects_v2")
            pages = paginator.paginate(
                Bucket=self.bucket,
                Prefix=prefix,
                PaginationConfig={"PageSize": 1000}
            )

            results = []
            for page in pages:
                for obj in (page.get("Contents") or []):
                    key_lower = obj["Key"].lower()
                    if key_lower.endswith((".jpg", ".jpeg", ".png", ".webp")):
                        lm = obj["LastModified"]
                        if from_time <= lm <= to_time:
                            results.append(obj["Key"])

            return results
        except Exception as e:
            logger.error(f"❌ Failed to list images in time range: {e}")
            return {"ok": False, "error": str(e)}
    
    def upload_image_to_s3(bucket_name: str, file_path: str, object_key: str) -> str:
        """
        Upload file từ local lên S3.
        Tự động set ContentType và trả về public URL hoặc S3 key.
        """
        s3 = boto3.client("s3")

        # Đảm bảo object_key không có ký tự lỗi
        object_key = object_key.strip("/")

        try:
            # Upload file
            s3.upload_file(
                Filename=file_path,
                Bucket=bucket_name,
                Key=object_key
            )

            print(f"✅ Uploaded to S3: s3://{bucket_name}/{object_key}")
            return object_key

        except Exception as e:
            print(f"❌ Failed to upload to S3: {e}")
            return None
    
    @staticmethod
    def upload_file_obj(img_stream, bucket_name: str, object_key: str) -> str:
        """
        Upload file object (e.g., BytesIO) directly to S3.
        """
        s3 = boto3.client("s3")
        try:
            s3.upload_fileobj(
                Fileobj=img_stream,
                Bucket=bucket_name,
                Key=object_key,
                ExtraArgs={"ContentType": "image/jpeg"}
            )

            print(f"✅ Uploaded annotated image to s3://{bucket_name}/{object_key}")
            logger.info(f"✅ Uploaded annotated image to s3://{bucket_name}/{object_key}")
            return object_key

        except Exception as e:
            print(f"❌ Failed to upload annotated image: {e}")
            logger.error(f"❌ Failed to upload annotated image: {e}")
            return None
