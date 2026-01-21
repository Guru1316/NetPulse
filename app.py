from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import socket
import time
import os
import json

app = Flask(__name__, static_folder='.', static_url_path='')
CORS(app)

# Serve the HTML frontend
@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route("/check", methods=["POST"])
def check_host():
    data = request.json
    host = data.get("host")
    test_type = data.get("testType", "full")

    if not host:
        return jsonify({"error": "No host provided"}), 400

    try:
        # DNS lookup
        start = time.time()
        ip = socket.gethostbyname(host)
        dns_time = time.time() - start

        # Simulate ping (in production, you'd use actual ping)
        ping_time = dns_time * 2 + 10  # Simulated

        result = {
            "host": host,
            "ip": ip,
            "reachable": True,
            "latency_ms": round(ping_time * 1000, 2),
            "dns_time_ms": round(dns_time * 1000, 2),
            "test_type": test_type,
            "timestamp": time.time(),
            "ports": {
                80: {"open": True, "service": "HTTP"},
                443: {"open": True, "service": "HTTPS"}
            }
        }

        # Add simulated data based on test type
        if test_type in ["full", "ping"]:
            result["packet_loss"] = 0
            result["jitter"] = round(ping_time * 1000 * 0.2, 2)

        return jsonify(result)

    except Exception as e:
        return jsonify({
            "host": host,
            "reachable": False,
            "error": str(e)
        })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)