import json

class Response:
    @staticmethod
    def create_error_response(status_code: int, message: str):
        return {
            "statusCode": status_code,
            "body": {
                "message": message
            }
        }
        
    @staticmethod
    def create_success_response(body: dict):
        return {
            "statusCode": 200,
            "body": json.dumps(body)
        }