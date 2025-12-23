# Paste vào đầu file
import threading
import time
from datetime import datetime

class Heartbeat:
    def __init__(self, interval=30):
        self.interval = interval
        self.stop_event = threading.Event()
        self.thread = None
    
    def _beat(self):
        counter = 0
        start = time.time()
        while not self.stop_event.is_set():
            counter += 1
            print(f"[💓 HEARTBEAT #{counter}] Alive | Elapsed: {time.time()-start:.1f}s")
            self.stop_event.wait(self.interval)
    
    def start(self):
        self.stop_event.clear()
        self.thread = threading.Thread(target=self._beat, daemon=True)
        self.thread.start()
    
    def stop(self):
        self.stop_event.set()
        if self.thread: self.thread.join(timeout=2)