import time
import threading
from config import *

RESEND_INTERVAL = 2.0  # seconds


class ReliableMulticast:
    def __init__(
        self,
        node_id,
        send_multicast_func,
        send_unicast_func,
        params,
        deliver_callback,
        request_retransmit_func
    ):
        self.node_id = node_id
        self.send_multicast = send_multicast_func     # func(msg)
        self.send_unicast = send_unicast_func         # func(node_id, msg)
        self.request_retransmit = request_retransmit_func
        self.deliver = deliver_callback

        self.is_leader = False
        self.epoch = 0
        self.seq = 0

        self.group_size = params.get("group_size", 1)

        # Buffers
        self.holdback_queue = {}   # seq -> msg
        self.message_log = {}      # leader: seq -> msg
        self.acks = {}             # leader: seq -> set(node_ids)

        self.running = True
        self.resender_thread = threading.Thread(target=self._resend_loop, daemon=True)
        self.resender_thread.start()

    # ---------------------------------------------------
    # ROLE MANAGEMENT
    # ---------------------------------------------------

    def set_leader(self, is_leader: bool):
        print(f"[MULTICAST] Role change. Leader = {is_leader}")
        self.is_leader = is_leader

        if is_leader:
            self.epoch += 1
            self.seq = 0
            self.message_log.clear()
            self.acks.clear()
            self.holdback_queue.clear()
            print(f"[MULTICAST] New epoch started: {self.epoch}")

    # ---------------------------------------------------
    # APPLICATION → MULTICAST
    # ---------------------------------------------------

    def multicast_update(self, data):
        if not self.is_leader:
            print("[MULTICAST] Reject update: not leader")
            return

        msg = {
            "type": "update",
            "epoch": self.epoch,
            "seq": self.seq,
            "sender": self.node_id,
            "data": data,
            "timestamp": time.time()
        }

        self.message_log[self.seq] = msg
        self.acks[self.seq] = {self.node_id}

        self.send_multicast(msg)
        self.deliver(data)

        self.seq += 1

    # ---------------------------------------------------
    # NETWORK → MULTICAST
    # ---------------------------------------------------

    def on_message(self, msg):
        mtype = msg.get("type")

        if mtype == "update":
            self._handle_update(msg)
        elif mtype == "ack":
            self._handle_ack(msg)
        elif mtype == "state_request":
            self._handle_state_request(msg)
        elif mtype == "state_sync":
            self._handle_state_sync(msg)

    # ---------------------------------------------------

    def _handle_update(self, msg):
        msg_epoch = msg["epoch"]

        if msg_epoch < self.epoch:
            return

        if msg_epoch > self.epoch:
            print("[MULTICAST] New epoch detected. Resyncing.")
            self.epoch = msg_epoch
            self.seq = 0
            self.holdback_queue.clear()

        seq = msg["seq"]

        if self.is_leader and msg["sender"] == self.node_id:
            return

        if seq == self.seq:
            self._deliver_and_advance(msg)
        elif seq > self.seq:
            self.holdback_queue[seq] = msg
            for missing in range(self.seq, seq):
                self.request_retransmit(missing)
        # else: duplicate → ignore

    # ---------------------------------------------------

    def _deliver_and_advance(self, msg):
        self.deliver(msg["data"])
        self._send_ack(msg["seq"])
        self.seq += 1

        while self.seq in self.holdback_queue:
            next_msg = self.holdback_queue.pop(self.seq)
            self.deliver(next_msg["data"])
            self._send_ack(next_msg["seq"])
            self.seq += 1

    # ---------------------------------------------------

    def _send_ack(self, seq):
        ack = {
            "type": "ack",
            "epoch": self.epoch,
            "seq": seq,
            "sender": self.node_id
        }
        self.send_unicast("LEADER", ack)

    # ---------------------------------------------------

    def _handle_ack(self, msg):
        if not self.is_leader:
            return

        if msg["epoch"] != self.epoch:
            return

        seq = msg["seq"]
        sender = msg["sender"]

        if seq not in self.acks:
            return

        self.acks[seq].add(sender)

        if len(self.acks[seq]) >= self.group_size:
            if seq in self.message_log:
                del self.message_log[seq]
            del self.acks[seq]

    # ---------------------------------------------------
    # RETRANSMISSION
    # ---------------------------------------------------

    def handle_retransmit_request(self, seq, requestor_id):
        if not self.is_leader:
            return

        if seq in self.message_log:
            resend = self.message_log[seq]
            self.send_unicast(requestor_id, resend)

    def _resend_loop(self):
        while self.running:
            if self.is_leader:
                for msg in list(self.message_log.values()):
                    self.send_multicast(msg)
            time.sleep(RESEND_INTERVAL)

    # ---------------------------------------------------
    # STATE SYNC
    # ---------------------------------------------------

    def request_state(self):
        msg = {
            "type": "state_request",
            "sender": self.node_id
        }
        self.send_unicast("LEADER", msg)

    def _handle_state_request(self, msg):
        if not self.is_leader:
            return

        snapshot = {
            "type": "state_sync",
            "epoch": self.epoch,
            "next_seq": self.seq,
            "log": self.message_log
        }

        self.send_unicast(msg["sender"], snapshot)

    def _handle_state_sync(self, msg):
        print("[MULTICAST] State sync received.")
        self.epoch = msg["epoch"]
        self.seq = msg["next_seq"]
        self.message_log = msg["log"]
        self.holdback_queue.clear()

    # ---------------------------------------------------

    def stop(self):
        self.running = False
