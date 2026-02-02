import socket
import threading
import time
from config import *
from utils import to_json, from_json


class Discovery:
    def __init__(self, peer_id, port, on_peer_discovered):
        self.peer_id = peer_id
        self.port = port
        self.on_peer_discovered = on_peer_discovered
        self.running = True

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
        except Exception:
            pass

        self.sock.bind(("", MULTICAST_PORT))

        mreq = socket.inet_aton(MULTICAST_GROUP) + socket.inet_aton("0.0.0.0")
        self.sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)

    def start(self):
        threading.Thread(target=self.listen, daemon=True).start()
        threading.Thread(target=self.broadcast, daemon=True).start()

    def stop(self):
        self.running = False
        try:
            self.sock.close()
        except:
            pass

    def broadcast(self):
        sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        sender.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)

        while self.running:
            msg = {
                "type": "discovery",
                "id": self.peer_id,
                "port": self.port
            }

            try:
                sender.sendto(to_json(msg), (MULTICAST_GROUP, MULTICAST_PORT))
            except Exception:
                pass

            time.sleep(DISCOVERY_INTERVAL)

    def listen(self):
        while self.running:
            try:
                data, addr = self.sock.recvfrom(BUFFER_SIZE)
                msg = from_json(data)

                if not msg:
                    continue

                if msg.get("type") == "discovery":
                    remote_id = msg["id"]
                    remote_port = msg["port"]

                    if remote_id != self.peer_id:
                        self.on_peer_discovered(remote_id, addr[0], remote_port)

            except OSError:
                break
            except Exception:
                pass
