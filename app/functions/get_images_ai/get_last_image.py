from app.functions import Authorization, Response
from app.utils import S3Utils
from datetime import datetime, timezone, timedelta

from app.config import AppConfig
from app.utils import DynamoDBClient, LoggerService

def run(payload):
    """
    Fetch all images saved to S3 within a 5-minute window and optimize speed.
    payload:
        - bucket: S3 bucket name (default ACT_NODE_AI_IMAGE_BUCKET)
        - group_code: prefix replacement (e.g. 'G-ADNLDE')
        - key: remaining part of the key (e.g. '20240924/images')
        - file_format: date format (default 'YYYYMMDD')
        - from_time: start time (default now - 5 minutes, UTC)
        - to_time: end time (default now, UTC)
    """
    LoggerService.log_info(msg=f"Start get_last_images {payload}")

    if not Authorization.is_user_in_group(payload):
        return Response.create_error_response(401, "Unauthorized")
  
    try:

        bucket = payload.get("bucket", AppConfig.ACT_NODE_AI_IMAGE_BUCKET)
        group_code = payload.get("group_code")
        key = payload.get("key")
        file_format = payload.get("file_format", "YYYYMMDD")

        if not group_code or not key:
            return Response.create_error_response(400, "Missing group_code or key")

        s3 = S3Utils(bucket=bucket)
        now = datetime.now(timezone.utc)
        from_time = payload.get("from_time") or (now - timedelta(minutes=5000))
        to_time = payload.get("to_time") or now
        LoggerService.log_info(msg=f"Step 3.1 : Get from_time {from_time} to_time {to_time}")
          
        day = format_date_time(now, file_format)
        base_prefix = f"{group_code}/{key}/{day}/images/"
        LoggerService.log_info(msg=f"Step 3.2 : Get base_prefix {base_prefix}")

        res = s3.get_latest_image_key(base_prefix, 1)
        if isinstance(res, dict) and not res.get("ok"):
            return Response.create_error_response(500, res.get("error", "Failed to list images"))
        return res

        images = []
        # dates = {
        #     format_date_time(from_time, file_format),
        #     format_date_time(to_time, file_format),
        # }

       
        # for d in dates:
        #     base_prefix = f"{group_code}/{key}/{d}/images/"
        #     res = s3.list_images_in_time_range(base_prefix, from_time, to_time)
        #     if isinstance(res, dict) and not res.get("ok"):
        #         return Response.create_error_response(500, res.get("error", "Failed to list images"))
        #     images.extend(res)

        # print(images, 'images')
        # return images
    except Exception as e:
        print("Error in MimamoriGenerator.run:", e)
        return Response.create_error_response(400, "Missing required arguments")
        


def format_date_time(dt: datetime, format: str) -> str:
    data = {
        'YYYY-MM-DD': "%Y-%m-%d",
        'YYYY-MM-DD HH:mm:ss': "%Y-%m-%d %H:%M:%S",
        'YYYYMMDD': "%Y%m%d",
    }
    """Format datetime to string with timezone"""
    return dt.strftime(data.get(format, "%Y%m%d"))
       
