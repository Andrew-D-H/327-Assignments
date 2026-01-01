import socket

HOST = '0.0.0.0'
PORT = 5000

# Get the hostname of the container/server
server_name = socket.gethostname()
msg = f"Hello from {server_name}"

s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.bind((HOST, PORT))
s.listen(1)
print("Server started on port", PORT)
print(f"Server message: {msg}")

while True:
    conn, addr = s.accept()
    print("Connection from:", addr)
    conn.send(msg.encode())
    conn.close()