import socket
import argparse
import time

container_name = socket.gethostname()

parser = argparse.ArgumentParser()
parser.add_argument('--type', default='text')
args = parser.parse_args()

MCAST_GRP = '224.1.1.1'
MCAST_PORT = 5007

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)

if args.type == 'text':
    msg = f"Hello from {container_name}"
    sock.sendto(msg.encode(), (MCAST_GRP, MCAST_PORT))
    print(f"Sent text: {msg}", flush=True)

# Send 5 JSON messages
elif args.type == 'json':
    import json
    import time as tm
    for i in range(5): 
        msg = json.dumps({
            "sensor": "humidity",
            "value": 48.2 + i,
            "sender": container_name,
            "ts": tm.time()
        })
        sock.sendto(msg.encode(), (MCAST_GRP, MCAST_PORT))
        print(f"Sent json: {msg}", flush=True)
        time.sleep(1)

# Send 5 binary messages
elif args.type == 'binary':
    import os
    for i in range(5): 
        msg = os.urandom(32)
        sock.sendto(msg, (MCAST_GRP, MCAST_PORT))
        print(f"Sent binary: [binary] {len(msg)} bytes, head={msg.hex()[:16]}", flush=True)
        time.sleep(1)

sock.close()