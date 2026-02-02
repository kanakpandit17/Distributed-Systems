import json
import socket

def to_json(data):
    return json.dumps(data).encode('utf-8')

def from_json(data):
    try:
        return json.loads(data.decode('utf-8'))
    except Exception:
        return None

def get_local_ip():
    try:
        # Dummy connection to determine preferred interface
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"
