import threading
import uuid
import time
from concurrent.futures import ThreadPoolExecutor

from bedrock_agentcore.runtime import BedrockAgentCoreApp
from strands import Agent
import sys
import os
sys.path.append(os.path.dirname(__file__))

app = BedrockAgentCoreApp()
from services import MimamoriGenerator, MimamoriAnalyse, MimamoriAnalysePreview
from utils import LoggerService


# Background task management
executor = ThreadPoolExecutor(max_workers=4)
background_tasks = {}
task_lock = threading.Lock()

@app.entrypoint
def invoke(payload):
    request_type = payload.get("type")
    
    # For long-running operations, return immediately
    if is_long_running_operation(request_type):
        return handle_long_running_request(payload)
    else:
        # Process short operations normally
        return handle_short_request(payload)

def is_long_running_operation(request_type):
    """Determine if this operation typically takes > 30 seconds"""
    long_running_types = ["mimamori_generator", "mimamori_analyse", "mimamori_analyse_preview"]
    return request_type in long_running_types

def handle_long_running_request(payload):
    """Handle long-running requests with immediate response"""
    task_id = str(uuid.uuid4())
    
    # Start background processing
    future = executor.submit(process_in_background, task_id, payload)
    
    # Track the task
    with task_lock:
        background_tasks[task_id] = {
            'status': 'processing',
            'future': future,
            'started_at': time.time(),
            'payload': payload
        }
    
    # Return immediately (prevents retries)
    return {
        "status": "accepted",
        "task_id": task_id,
        "message": "Request accepted for background processing",
        "estimated_completion": "2-5 minutes"
    }

def handle_short_request(payload):
    """Handle requests that complete quickly"""
    if payload.get("type") == "mimamori_analyse_preview":
        mimamori_analyse_preview = MimamoriAnalysePreview()
        return mimamori_analyse_preview.run(payload)
    else:
        return {"error": "Unknown quick operation", "status": "error"}

def process_in_background(task_id, payload):
    """Process the actual work in background thread"""
    try:
        LoggerService.log_info(msg=f"Start process_in_background ===> {task_id} {payload}")
        request_type = payload.get("type")
        if request_type == "mimamori_analyse_preview":
            mimamori_analyse_preview = MimamoriAnalysePreview()
            result = mimamori_analyse_preview.run(payload)
        elif request_type == "mimamori_generator":
            mimamori_generator = MimamoriGenerator()
            result = mimamori_generator.run(payload)
        elif request_type == "mimamori_analyse":
            mimamori_analyse = MimamoriAnalyse()
            result = mimamori_analyse.run(payload)
        else:
            result = {"error": "Unknown operation", "status": "error"}
        
        # Update task status
        with task_lock:
            if task_id in background_tasks:
                background_tasks[task_id].update({
                    'status': 'completed',
                    'result': result,
                    'completed_at': time.time()
                })
        
        return result
        
    except Exception as e:
        
        with task_lock:
            if task_id in background_tasks:
                background_tasks[task_id].update({
                    'status': 'failed',
                    'error': str(e),
                    'completed_at': time.time()
                })
        
        LoggerService.log_info(msg=f"Error in process_in_background ===> {task_id} {payload} {e}")
        raise e

if __name__ == "__main__":
    app.run()