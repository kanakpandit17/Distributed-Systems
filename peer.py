import socket
import uuid
from discovery import Discovery
from election import Election
from multicast import ReliableMulticast
from state import Canvas
from config import *

print("Peer starting...")

peer_id = str(uuid.uuid4())
peers = {}
leader_id = None

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
sock.bind(("", UNICAST_PORT))

canvas = Canvas(CANVAS_SIZE)

def send(msg):
    for ip in peers.values():
        sock.sendto(str(msg).encode(), (ip, UNICAST_PORT))

def deliver(payload):
    x, y, color = payload
    canvas.apply_update(x, y, color)
    print("Applied:", payload)

def on_leader(lid):
    global leader_id
    leader_id = lid
    print("Leader elected:", lid)

rm = ReliableMulticast(False, send, deliver)
election = Election(peer_id, send, on_leader)

def on_peer_seen(pid, ip):
    peers[pid] = ip
    print("Discovered peer:", pid, ip)

discovery = Discovery(peer_id, on_peer_seen)
discovery.start()
election.start()

print("Waiting for peers...")

while True:
    data, _ = sock.recvfrom(4096)
    msg = eval(data.decode())
    election.on_message(msg)
    rm.on_message(msg)
