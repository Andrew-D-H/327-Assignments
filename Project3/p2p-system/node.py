import requests
import threading
import time
import os
from flask import Flask, request, jsonify
import uuid

app = Flask(__name__)

node_id = str(uuid.uuid4())
peers = set()

# Get environment variables for bootstrap and node URL
bootstrap_url = os.environ.get("BOOTSTRAP_URL", "http://localhost:5000")
node_url = os.environ.get("NODE_URL", "http://localhost:5000")
update_interval = int(os.environ.get("PEER_UPDATE_INTERVAL", 5))  # seconds

def register_with_bootstrap():
    """Register with the bootstrap node and get the initial peer list."""
    try:
        res = requests.post(f"{bootstrap_url}/register", json={"peer_address": node_url})
        print(f"Register response: {res.status_code} {res.text}")
        # Get initial peer list (without ourself)
        peer_list = requests.get(f"{bootstrap_url}/peers").json().get("peers", [])
        for p in peer_list:
            if p != node_url:
                peers.add(p)
        print(f"Initial peers from bootstrap: {peers}")
    except Exception as e:
        print(f"Exception during bootstrap registration: {e}")

def update_peers_from_peers():
    """Periodically update the peer list by querying other known peers."""
    while True:
        current_peers = list(peers)
        for peer in current_peers:
            try:
                res = requests.get(f"{peer}/peers", timeout=2)
                peer_list = res.json().get("peers", [])
                for p in peer_list:
                    if p != node_url and p not in peers:
                        peers.add(p)
            except Exception as e:
                # Peer might be down, ignore
                continue
        time.sleep(update_interval)

@app.route("/peers", methods=["GET"])
def get_peers():
    """Return the current list of known peers."""
    return jsonify({"peers": list(peers)})

@app.route("/register", methods=["POST"])
def register_peer():
    """Allow another peer to register (not needed if using only bootstrap for registration)."""
    data = request.get_json()
    peer_address = data.get("peer_address")
    if peer_address and peer_address != node_url:
        peers.add(peer_address)
        return jsonify({"status": "registered", "peers": list(peers)})
    return jsonify({"status": "failed", "reason": "Invalid peer_address"}), 400

@app.route("/message", methods=["POST"])
def receive_message():
    """Receive and display a message from another peer."""
    data = request.get_json()
    sender = data.get("sender")
    msg = data.get("msg")
    if sender and msg:
        print(f"Received from {sender}: {msg}", flush=True)
        return jsonify({"status": "received"})
    return jsonify({"status": "error", "reason": "Missing sender or msg"}), 400

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    # Register with bootstrap node at startup
    register_with_bootstrap()
    # Start the peer update thread
    threading.Thread(target=update_peers_from_peers, daemon=True).start()
    app.run(host="0.0.0.0", port=port)