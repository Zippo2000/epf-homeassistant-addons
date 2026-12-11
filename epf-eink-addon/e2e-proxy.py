#!/usr/bin/env python3
"""Recording forward proxy for the firmware E2E chain.

    virtual ESP32 (sim)  ->  this proxy :5001  ->  add-on server :5000

Forwards every request/response byte-for-byte; for GET /download it
additionally records the FULL response (headers + hex body) to the given
path so e2e-check.py can decode the frame the server actually sent and
compare it byte-exactly against the virtual panel dump. (Needed because
IMAGE_ORDER=random picks a different photo per /download call — a
pre-fetched "expected" copy would never match.)
"""
import socket
import sys
import threading

LISTEN_PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5001
TARGET_HOST = sys.argv[2] if len(sys.argv) > 2 else "host.docker.internal"
TARGET_PORT = int(sys.argv[3]) if len(sys.argv) > 3 else 5000
REC_PATH = sys.argv[4] if len(sys.argv) > 4 else "/rec/frame-response.bin"


def pump(src, dst):
    try:
        while True:
            data = src.recv(65536)
            if not data:
                break
            dst.sendall(data)
    except OSError:
        pass
    finally:
        try:
            dst.shutdown(socket.SHUT_WR)
        except OSError:
            pass


def handle(client):
    # Read the request head byte-by-byte so we can see the path.
    head = b""
    while b"\r\n\r\n" not in head:
        chunk = client.recv(1)
        if not chunk:
            client.close()
            return
        head += chunk
    path = head.split(b" ")[1] if b" " in head else b""
    try:
        target = socket.create_connection((TARGET_HOST, TARGET_PORT), timeout=120)
    except OSError as exc:
        print(f"proxy: cannot reach target: {exc}", flush=True)
        client.close()
        return
    target.sendall(head)
    if path.startswith(b"/download"):
        with open(REC_PATH, "wb") as rec:
            try:
                while True:
                    data = target.recv(65536)
                    if not data:
                        break
                    client.sendall(data)
                    rec.write(data)
            except OSError:
                pass
            finally:
                try:
                    client.shutdown(socket.SHUT_WR)
                except OSError:
                    pass
        print(f"proxy: recorded {path.decode()} -> {REC_PATH}", flush=True)
    else:
        threading.Thread(target=pump, args=(target, client), daemon=True).start()
        pump(client, target)
    client.close()
    target.close()


def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", LISTEN_PORT))
    srv.listen(8)
    print(f"proxy: listening on :{LISTEN_PORT} -> {TARGET_HOST}:{TARGET_PORT}", flush=True)
    while True:
        client, _ = srv.accept()
        threading.Thread(target=handle, args=(client,), daemon=True).start()


if __name__ == "__main__":
    main()
