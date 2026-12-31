import json
import socket


def send_hidden(event):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(1)
        sock.connect("/run/armada/session.sock")
        sock.sendall((json.dumps({"action": "sugar1_pad_event", "event": event}) + "\n").encode())
        with sock.makefile("rb") as stream:
            reply = json.loads(stream.readline() or b"{}")
        if not reply.get("ok"):
            raise OSError(reply.get("error", "Gamepad unavailable"))
