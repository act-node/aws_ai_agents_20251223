import os
import json
import logging
import boto3
import requests

from botocore.session import Session
from botocore.awsrequest import AWSRequest
from botocore.auth import SigV4Auth
from urllib.parse import urlparse

from .logUtils import LoggerService

from app.config import AppConfig

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class AppSyncClient:
    def __init__(self, endpoint: str = None, region: str = None, auth_mode: str = "IAM", api_key: str = None):
        self.region = region or AppConfig.AWS_REGION
        self.endpoint = endpoint or AppConfig.get_appsync_graphql_endpoint()
        self.auth_mode = (auth_mode or "IAM").upper()
        self.api_key = api_key or os.getenv("APPSYNC_API_KEY")

        if not self.endpoint:
            raise ValueError("AppSync GraphQL endpoint is required. Set APPSYNC_GRAPHQL_ENDPOINT or pass endpoint argument.")


        self.appsync_admin = boto3.client("appsync", region_name=self.region)

    # ===== Internal helpers =====
    def _headers_api_key(self):
        if not self.api_key:
            raise ValueError("AppSync API Key is missing. Set APPSYNC_API_KEY or pass api_key.")
        return {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
        }

    def _headers_iam(self, body_bytes: bytes):
        # Lấy credentials từ botocore session
        session = Session()
        creds = session.get_credentials()
        if creds is None:
            LoggerService.log_info(msg="No AWS credentials available for IAM signing")
            raise ValueError("No AWS credentials available for IAM signing")

        frozen = creds.get_frozen_credentials()

        parsed = urlparse(self.endpoint)
        # Tạo AWSRequest và ký SigV4 cho service 'appsync'
        aws_req = AWSRequest(
            method="POST", 
            url=self.endpoint, 
            data=body_bytes, 
            headers={
                "Content-Type": "application/json",
                "Host": parsed.netloc,
                },
        )

        SigV4Auth(frozen, "appsync", self.region).add_auth(aws_req)

        # Trả headers đã ký
        return dict(aws_req.headers.items())

    # ===== Public GraphQL methods =====
    def query(self, query: str, variables: dict = None, operation_name: str = None):
        payload = {"query": query}
        if variables:
            payload["variables"] = variables
        if operation_name:
            payload["operationName"] = operation_name
        return self._post_graphql(payload)

    def mutation(self, mutation: str, variables: dict = None, operation_name: str = None):
        payload = {"query": mutation}
        if variables:
            payload["variables"] = variables
        if operation_name:
            payload["operationName"] = operation_name
        return self._post_graphql(payload)

    def _post_graphql(self, payload: dict):
        LoggerService.log_info(msg=f"=== Start AppSyncClient._post_graphql self.endpoint: {self.endpoint}")
        # Serialize payload and sign (for IAM)
        body = json.dumps(payload, separators=(",", ":"))
        body_bytes = body.encode("utf-8")

        # Select headers by auth mode
        if self.auth_mode == "API_KEY":
            headers = self._headers_api_key()
        elif self.auth_mode in ("IAM", "AWS_IAM"):
            headers = self._headers_iam(body_bytes)
        else:
            raise ValueError(f"Unsupported auth_mode: {self.auth_mode}")

        # Call AppSync GraphQL endpoint
        resp = requests.post(self.endpoint, headers=headers, data=body_bytes)

        # Parse JSON safely
        try:
            data = resp.json()
            LoggerService.log_info(msg=f"=== AppSyncClient._post_graphql data: {str(data)}")
        except Exception:
            safe_text = resp.text.encode("utf-8", errors="ignore").decode("utf-8")
            data = {"status_code": resp.status_code, "text": safe_text}

        # ASCII-safe logging to avoid Windows charmap issues
        # try:
        #     print("appsync_response", json.dumps({
        #         "status_code": resp.status_code,
        #         "data": data
        #     }, ensure_ascii=True))
        # except Exception:
        #     print(f"appsync_response status={resp.status_code}")

        return data
