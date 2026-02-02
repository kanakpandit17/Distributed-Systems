import socket
import threading
import uuid
import time
from config import *
from utils import to_json, from_json, get_local_ip

from discovery import Discovery
from election import Election
from multicast import ReliableMulticast
from heartbeat import FailureDetector
from state import Canvas


class Node:
    def __init__(self):
        self.node_id = str(uuid.uuid4())
        self.peers = {}          # id -> (ip, port)
        self.leader_id = None
        self.running = True

        self.canvas = Canvas(CANVAS_SIZE)

        # ---------------- NETWORK ----------------
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            self.sock.bind(("", UNICAST_PORT))
            self.port = UNICAST_PORT
        except OSError:
            self.sock.bind(("", 0))
            self.port = self.sock.getsockname()[1]

        print(f"[NODE] {self.node_id} listening on port {self.port}")

        # ---------------- COMPONENTS ----------------
        self.discovery = Discovery(self.node_id, self.port, self.on_peer_discovered)

        self.election = Election(
            self.node_id,
            lambda: list(self.peers.keys()),
            self.send_unicast,
            self.on_leader_elected
        )

        # IMPORTANT: use FD exactly as implemented in heartbeat.py
        self.fd = FailureDetector(
            self.node_id,
            self.broadcast_message,
            self.start_election
        )

        # IMPORTANT: match your real multicast.py signature
        self.rm = ReliableMulticast(
            self.node_id,
            self.broadcast_message,
            self.send_unicast,
            {"group_size": lambda: len(self.peers) + 1},
            self.deliver_update,
            self.request_retransmit
        )

    # =====================================================
    # LIFECYCLE
    # =====================================================

    def start(self):
        print(f"[NODE] Starting at {get_local_ip()}:{self.port}")

        self.discovery.start()
        self.fd.start()

        threading.Thread(target=self.listen, daemon=True).start()

        print("[NODE] Waiting for discovery before election...")
        threading.Timer(2.0, self.start_election).start()

        try:
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop()

    def stop(self):
        print("[NODE] Stopping...")
        self.running = False
        self.discovery.stop()
        self.fd.stop()
        self.rm.stop()
        self.sock.close()

    # =====================================================
    # NETWORK
    # =====================================================

    def send_unicast(self, target_id, msg):
        if target_id in self.peers:
            try:
                self.sock.sendto(to_json(msg), self.peers[target_id])
            except Exception as e:
                print(f"[NODE] Send error: {e}")

    def broadcast_message(self, msg):
        for pid in list(self.peers.keys()):
            self.send_unicast(pid, msg)

    # =====================================================
    # DISCOVERY
    # =====================================================

    def on_peer_discovered(self, peer_id, ip, port):
        if peer_id == self.node_id:
            return

        if peer_id not in self.peers:
            print(f"[DISCOVERY] Peer joined: {peer_id} @ {ip}:{port}")
            self.peers[peer_id] = (ip, port)

    # =====================================================
    # LEADER CALLBACK
    # =====================================================

    def on_leader_elected(self, leader_id):
        if self.leader_id == leader_id:
            return

        print(f"[ELECTION] New leader: {leader_id}")

        self.leader_id = leader_id
        is_me = (leader_id == self.node_id)

        self.rm.set_leader(is_me)

        # THIS IS CRITICAL
        self.fd.set_leader_mode(is_me)

    # =====================================================
    # ELECTION
    # =====================================================

    def start_election(self):
        self.election.start_election()

    # =====================================================
    # MULTICAST
    # =====================================================

    def deliver_update(self, data):
        x, y, color = data["x"], data["y"], data["color"]
        print(f"[DELIVER] {x},{y} -> {color}")
        self.canvas.update_pixel(x, y, color)

    def request_retransmit(self, seq):
        if self.leader_id:
            self.send_unicast(self.leader_id, {
                "type": "retransmit_req",
                "seq": seq
            })

    # =====================================================
    # APPLICATION
    # =====================================================

    def request_pixel_update(self, x, y, color):

        # no local cooldown blocking
        data = {"x": x, "y": y, "color": color}

        if self.leader_id == self.node_id:
            self.rm.multicast_update(data)

        elif self.leader_id:
            self.send_unicast(self.leader_id, {
                "type": "client_request",
                "data": data
            })
        else:
            print("[APP] No leader available.")
            return False

        return True

    # =====================================================
    # LISTENER
    # =====================================================

    def listen(self):
        while self.running:
            try:
                data, addr = self.sock.recvfrom(BUFFER_SIZE)
                msg = from_json(data)
                if msg:
                    self.handle_message(msg, addr)
            except:
                break

    # =====================================================
    # ROUTER
    # =====================================================

    def handle_message(self, msg, addr):
        mtype = msg.get("type")

        if mtype in ("election", "leader"):
            self.election.on_message(msg)

        elif mtype == "heartbeat":
            self.fd.on_heartbeat(msg)

        elif mtype in ("update", "ack", "state_request", "state_sync"):
            self.rm.on_message(msg)

        elif mtype == "retransmit_req":
            if self.leader_id == self.node_id:
                self.rm.handle_retransmit_request(
                    msg["seq"], msg.get("sender"), self.send_unicast
                )

        elif mtype == "client_request":
            if self.leader_id == self.node_id:
                data = msg["data"]
                self.rm.multicast_update(data)
