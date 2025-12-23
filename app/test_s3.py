import os
from app.utils import S3Utils
from app.config import AppConfig

def main(event, context): 
    # ✅ Cấu hình key ảnh trên S3 (ví dụ)
    key = "G-ADNLDE/QB9anDT1dTkFWF7APHCJ76dt/20251031/images/P25103110543010.jpg"  # sửa lại theo key thực tế trên S3
    output_dir = "/Users/thaotm/Documents/2NF/image_act-node"  # Lưu ở thư mục hiện tại

    # ✅ Khởi tạo S3Utils
    s3 = S3Utils(bucket=AppConfig.ACT_NODE_AI_IMAGE_BUCKET, region=AppConfig.AWS_REGION)

    # ✅ Gọi hàm tải ảnh và lưu về local
    output_path = os.path.join(output_dir, os.path.basename(key))
    result = s3.save_image_from_s3(key, output_path)

    if result["ok"]:
        print(f"✅ Đã lưu ảnh: {result['path']} ({result['format']})")
    else:
        print(f"❌ Lỗi khi tải ảnh: {result['error']}")