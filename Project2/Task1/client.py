import socket
import random

servers = ['server1', 'server2', 'server3']
port = 5000

# Pick a random server
server = random.choice(servers)

try:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect((server, port))
    ip, local_port = s.getsockname()
    remote_ip, remote_port = s.getpeername()
    print(f"[client] attempting connection to anycast -> {server} ({remote_ip}:{remote_port})")
    s.send(b'Hi')
    data = s.recv(1024)
    print(f"[client] received: {data.decode()}")
    s.close()
except Exception as e:
    print(f"[client] Error connecting to {server}: {e}")