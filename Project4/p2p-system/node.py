import requests
import threading
import time
import os
import hashlib
import logging
from flask import Flask, request, jsonify, send_from_directory, Response
import uuid

# --- logging (controlled via LOG_LEVEL env var; default WARNING) ---
LOG_LEVEL = os.environ.get("LOG_LEVEL", "WARNING").upper()
logging.basicConfig(level=getattr(logging, LOG_LEVEL, logging.WARNING), format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("p2p-node")

app = Flask(__name__)

node_id = str(uuid.uuid4())
peers = set()

# Get environment variables for bootstrap and node URL; normalize (no trailing slash)
bootstrap_url = os.environ.get("BOOTSTRAP_URL", "http://localhost:5000").rstrip("/")
node_url = os.environ.get("NODE_URL", "http://localhost:5000").rstrip("/")
update_interval = int(os.environ.get("PEER_UPDATE_INTERVAL", 5))  # seconds

# Storage dir
STORAGE_DIR = "./storage"
os.makedirs(STORAGE_DIR, exist_ok=True)

# In-memory KV store
kv_store = {}
kv_lock = threading.Lock()

# SHA-1 helper
def sha1_hex(s: str) -> str:
    return hashlib.sha1(s.encode("utf-8")).hexdigest()

def get_all_nodes():
    nodes = set(peers)
    nodes.add(node_url)
    return list(nodes)

def get_sorted_node_hashes():
    nodes = get_all_nodes()
    node_hashes = []
    for n in nodes:
        h = int(sha1_hex(n), 16)
        node_hashes.append((h, n))
    node_hashes.sort(key=lambda x: x[0])
    return node_hashes

def hash_key_to_node(key: str) -> str:
    node_hashes = get_sorted_node_hashes()
    if not node_hashes:
        return node_url
    key_hash = int(sha1_hex(key), 16)
    for node_hash, node in node_hashes:
        if node_hash >= key_hash:
            return node
    return node_hashes[0][1]

# Bootstrap / peer management
def register_with_bootstrap():
    # If this node is the bootstrap, don't POST to itself (it won't be listening yet)
    if bootstrap_url == node_url:
        return

    attempt = 0
    while True:
        attempt += 1
        try:
            res = requests.post(f"{bootstrap_url}/register", json={"peer_address": node_url}, timeout=5)
            # Try to fetch peers from bootstrap
            try:
                peer_list = requests.get(f"{bootstrap_url}/peers", timeout=5).json().get("peers", [])
                for p in peer_list:
                    if p != node_url:
                        peers.add(p)
            except Exception:
                pass
            break
        except Exception:
            time.sleep(2)

def update_peers_from_peers():
    while True:
        current_peers = list(peers)
        for peer in current_peers:
            try:
                res = requests.get(f"{peer}/peers", timeout=2)
                peer_list = res.json().get("peers", [])
                for p in peer_list:
                    if p != node_url and p not in peers:
                        peers.add(p)
            except Exception:
                continue
        time.sleep(update_interval)

@app.route("/peers", methods=["GET"])
def get_peers():
    return jsonify({"peers": list(peers)})

@app.route("/register", methods=["POST"])
def register_peer():
    data = request.get_json(silent=True) or {}
    peer_address = data.get("peer_address")
    if peer_address and peer_address != node_url:
        peers.add(peer_address)
        return jsonify({"status": "registered", "peers": list(peers)})
    return jsonify({"status": "failed", "reason": "Invalid peer_address"}), 400

@app.route("/message", methods=["POST"])
def receive_message():
    data = request.get_json(silent=True) or {}
    sender = data.get("sender")
    msg = data.get("msg")
    if sender and msg:
        return jsonify({"status": "received"})
    return jsonify({"status": "error", "reason": "Missing sender or msg"}), 400

# File upload/download endpoints
@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({"status": "failed", "reason": "no file part"}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({"status": "failed", "reason": "empty filename"}), 400

    save_path = os.path.join(STORAGE_DIR, file.filename)
    try:
        file.save(save_path)
        return jsonify({"status": "uploaded", "filename": file.filename})
    except Exception as e:
        return jsonify({"status": "failed", "reason": str(e)}), 500

@app.route('/download/<path:filename>', methods=['GET'])
def download_file(filename):
    full_path = os.path.join(STORAGE_DIR, filename)
    if not os.path.exists(full_path):
        return jsonify({"status": "failed", "reason": "file not found"}), 404
    return send_from_directory(STORAGE_DIR, filename, as_attachment=True)

# Key-Value endpoints with DHT routing
@app.route("/kv", methods=["POST"])
def kv_put():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"status": "failed", "reason": "invalid or missing JSON body"}), 400

    key = data.get("key")
    value = data.get("value")
    if key is None or value is None:
        return jsonify({"status": "failed", "reason": "missing key or value"}), 400

    responsible = hash_key_to_node(key)
    if responsible != node_url:
        # log forwarding if enabled
        logger.info("Forwarding key '%s' to %s (POST)", key, responsible)
        try:
            res = requests.post(f"{responsible}/kv", json=data, timeout=5)
            logger.info("Forward result: %s %s", res.status_code, res.text)
            return Response(res.content, status=res.status_code, content_type=res.headers.get("Content-Type", "application/json"))
        except Exception as e:
            return jsonify({"status": "failed", "reason": f"forwarding error: {e}"}), 502

    with kv_lock:
        kv_store[key] = value

    return jsonify({"status": "stored", "key": key}), 201

@app.route("/kv/<key>", methods=["GET"])
def kv_get(key):
    responsible = hash_key_to_node(key)
    if responsible != node_url:
        logger.info("Forwarding GET for key '%s' to %s", key, responsible)
        try:
            res = requests.get(f"{responsible}/kv/{key}", timeout=5)
            logger.info("Forward GET result: %s", res.status_code)
            return Response(res.content, status=res.status_code, content_type=res.headers.get("Content-Type", "application/json"))
        except Exception as e:
            return jsonify({"status": "failed", "reason": f"forwarding error: {e}"}), 502

    with kv_lock:
        if key in kv_store:
            return jsonify({"status": "ok", "key": key, "value": kv_store[key]}), 200
        else:
            return jsonify({"status": "not_found", "key": key}), 404

@app.route("/kv/keys", methods=["GET"])
def kv_keys():
    with kv_lock:
        return jsonify({"keys": list(kv_store.keys())}), 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    # Register with bootstrap (bootstrap skips posting to itself)
    register_with_bootstrap()
    # Start the peer update thread
    threading.Thread(target=update_peers_from_peers, daemon=True).start()
    app.run(host="0.0.0.0", port=port)  