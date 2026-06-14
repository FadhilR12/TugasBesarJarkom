import socket
import sys
import threading
import os
from datetime import datetime
import time

TCP_PORT = 8000
UDP_PORT = 9000
HOST = '0.0.0.0'

CONTENT_TYPES = {
    ".html": "text/html",
    ".css":  "text/css",
    ".js":   "application/javascript",
    ".png":  "image/png",
    ".jpg":  "image/jpeg",
    ".jpeg": "image/jpeg",
    ".ico":  "image/x-icon",
}

def log(message):
    print(f"{datetime.now()} - {message}")

def handle_client(conn, addr):
    start = time.time()
    try:
        conn.settimeout(10)
        request = conn.recv(1024).decode()
        if not request:
            return
        first_line = request.split("\r\n")[0]
        parts = first_line.split(" ")
        path = parts[1] if len(parts) > 1 else "/"
        if path == "/":
            path = "/index.html"
        file_path = os.path.join("HTML", path.lstrip("/"))
        if not os.path.exists(file_path):
            response = "HTTP/1.1 404 Not Found\r\nContent-Type: text/html\r\nConnection: close\r\n\r\n<h1>404 Not Found</h1>"
            conn.sendall(response.encode())
            log("File not found")
            return
        ext = os.path.splitext(file_path)[1].lower()
        content_type = CONTENT_TYPES.get(ext, "application/octet-stream")
        with open(file_path, "rb") as f:
            content = f.read()
        header = ("HTTP/1.1 200 OK\r\n"
                f"Content-Type: {content_type}\r\n"
                f"Content-Length: {len(content)}\r\n"
                "Connection: close\r\n\r\n")
        conn.sendall(header.encode() + content)
        elapsed = round((time.time() - start) * 1000, 2)
        log( f"[{threading.current_thread().name}] Sent {len(content)} bytes to {addr} in {elapsed}ms")
    except socket.timeout:
        log(f"Connection timed out for {addr}")
    except Exception as e:
        log(f"Error handling client {addr}: {e}")
    finally:
        conn.close()

def tcp_server(mode):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, TCP_PORT))
    server.listen(5)
    log(f"TCP Server listening on {HOST}:{TCP_PORT} in {mode} mode")
    while True:
        conn, addr = server.accept()
        log(f"Accepted connection from {addr}")
        if mode == "threaded":
            threading.Thread(target=handle_client, args=(conn, addr)).start()
        else:
            handle_client(conn, addr)

def udp_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server.bind((HOST, UDP_PORT))
    log(f"UDP Server listening on {HOST}:{UDP_PORT}")
    while True:
        data, addr = server.recvfrom(1024)
        log(f"Received UDP message from {addr}: {data.decode()}")
        server.sendto(data, addr)

if __name__ == "__main__":
    mode = "threaded"
    if len(sys.argv) > 1 and sys.argv[1] == "single":
        mode = "single"
    udp_thread = threading.Thread(target=udp_server, daemon=True)
    udp_thread.start()
    tcp_server(mode)