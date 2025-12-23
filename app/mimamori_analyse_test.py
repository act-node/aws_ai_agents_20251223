import sys
import os
sys.path.append(os.path.dirname(__file__))

from services import MimamoriAnalyse
import json

def run(event, context): 
    body = event.get("body")
    if isinstance(body, str):
        body = json.loads(body)
    elif not body:
        body = event
    
    mimamori_analyse = MimamoriAnalyse()
    return mimamori_analyse.run(body)
