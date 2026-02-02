import time
import threading
from config import *

class FailureDetector:
    def __init__(self, node_id, send_heartbeat_func, trigger_election_func):
        self.node_id = node_id
        self.send_heartbeat_func = send_heartbeat_func
        self.trigger_election_func = trigger_election_func

        self.running = False
        self.is_leader = False
        self.last_heartbeat = time.time()
        self.leader_id = None

    def start(self):
        self.running = True
        threading.Thread(target=self.loop, daemon=True).start()

    def stop(self):
        self.running = False

    # -----------------------------
    # IMPORTANT: compatibility API
    # -----------------------------
    def set_leader_mode(self, is_leader):
        self.is_leader = is_leader
        if not is_leader:
            self.last_heartbeat = time.time()

    # also keep the newer API if you used it elsewhere
    def set_leader(self, leader_id, is_leader):
        self.leader_id = leader_id
        self.is_leader = is_leader
        if not is_leader:
            self.last_heartbeat = time.time()

    def on_heartbeat(self, msg):
        self.last_heartbeat = time.time()
        self.leader_id = msg.get("id")

    def loop(self):
        while self.running:
            if self.is_leader:
                self.send_heartbeat_func({
                    "type": "heartbeat",
                    "id": self.node_id
                })
                time.sleep(HEARTBEAT_INTERVAL)
            else:
                if time.time() - self.last_heartbeat > HEARTBEAT_TIMEOUT:
                    print("[FD] Leader failure detected!")
                    self.last_heartbeat = time.time()
                    self.trigger_election_func()
                time.sleep(1)
