import socket

# create TCP socket
server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

# bind  the  socket to localhost on port 12345
server_socket.bind(('0.0.0.0', 12345))

# listens for oncoming connections (up to 5 people)
server_socket.listen(5)
print("Server is listening on port 12345...")

while True:
    # wait new client to connect
    client_socket, addr = server_socket.accept()
    print("Connected by", addr)
    
    # receive data from client 
    data = client_socket.recv(1024)
    print("Received:", data.decode())
    
    # close connection
    client_socket.close()