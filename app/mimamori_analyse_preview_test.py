import sys
import os
sys.path.append(os.path.dirname(__file__))

from services import MimamoriAnalysePreview
import json

def run(event, context): 
    body = event.get("body")
    if isinstance(body, str):
        body = json.loads(body)
    elif not body:
        body = event

    mimamori_analyse_preview = MimamoriAnalysePreview()
    return mimamori_analyse_preview.run(body)
