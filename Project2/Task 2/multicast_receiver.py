import socket
import struct
import time
import argparse
import subprocess
import threading
import sys

def live_tcpdump(proc):
    for line in proc.stdout:
        print("[tcpdump]", line.strip())

#Determines how long to receieve messages
parser = argparse.ArgumentParser()
parser.add_argument('--duration', type=int, default=20)
args = parser.parse_args()

# Multicast group address and port
MCAST_GRP = '224.1.1.1'
MCAST_PORT = 5007

# Start tcpdump 
tcpdump_cmd = [
    "tcpdump", "-n", "-l", "-vv", "-i", "eth0", f"udp port {MCAST_PORT}"
]
tcpdump_proc = subprocess.Popen(
    tcpdump_cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1
)
print("Started tcpdump...")

# Start live tcpdump printer thread
tcpdump_thread = threading.Thread(target=live_tcpdump, args=(tcpdump_proc,), daemon=True)
tcpdump_thread.start()

# Create a UDP socket
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
sock.bind(('', MCAST_PORT))

# Join the multicast group
group = socket.inet_aton(MCAST_GRP)
mreq = struct.pack('4sL', group, socket.INADDR_ANY)
sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)

print("Joined multicast group")

start = time.time()
sock.settimeout(1)  

try:
    while time.time() - start < args.duration:
        try:
            data, addr = sock.recvfrom(1024)
            try:
                print("Received:", data.decode(), "from", addr)
            except:
                print("Received binary:", data, "from", addr)
        except:
            pass 
finally:
    print("Leaving multicast group")
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_DROP_MEMBERSHIP, mreq)
    sock.close()
    # Stop tcpdump
    tcpdump_proc.terminate()
    tcpdump_thread.join(timeout=2)