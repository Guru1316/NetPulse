from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import socket
import time
import random
import json
from datetime import datetime
import concurrent.futures
import ping3  # You'll need to install this: pip install ping3

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Store history in memory (in production, use a database)
history = []

def perform_dns_lookup(host):
    """Perform DNS lookup for a host"""
    try:
        start = time.time()
        ip = socket.gethostbyname(host)
        end = time.time()
        return {
            "success": True,
            "ip": ip,
            "time_ms": round((end - start) * 1000, 2)
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

def perform_ping_test(host, count=3):
    """Perform ping test to host"""
    try:
        total_time = 0
        successful_pings = 0
        
        for i in range(count):
            try:
                # Using ping3 library for actual ping
                response_time = ping3.ping(host, timeout=2)
                if response_time is not None:
                    total_time += response_time * 1000  # Convert to ms
                    successful_pings += 1
                time.sleep(0.5)  # Wait between pings
            except:
                continue
        
        if successful_pings > 0:
            return {
                "success": True,
                "packet_loss": round(((count - successful_pings) / count) * 100, 2),
                "avg_latency_ms": round(total_time / successful_pings, 2),
                "packets_sent": count,
                "packets_received": successful_pings
            }
        else:
            return {
                "success": False,
                "error": "All ping requests failed"
            }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

def check_common_ports(host):
    """Check common ports on a host"""
    common_ports = {
        80: "HTTP",
        443: "HTTPS",
        22: "SSH",
        21: "FTP",
        25: "SMTP",
        53: "DNS",
        3306: "MySQL",
        5432: "PostgreSQL"
    }
    
    results = {}
    
    def check_port(port, description):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            result = sock.connect_ex((host, port))
            sock.close()
            return {
                "port": port,
                "service": description,
                "open": result == 0
            }
        except:
            return {
                "port": port,
                "service": description,
                "open": False
            }
    
    # Check ports in parallel
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = []
        for port, description in common_ports.items():
            futures.append(executor.submit(check_port, port, description))
        
        for future in concurrent.futures.as_completed(futures):
            result = future.result()
            results[result["port"]] = result
    
    return results

def get_server_info(host):
    """Get server information (simulated for this example)"""
    # In a real implementation, you might use:
    # - HTTP headers analysis
    # - SSL certificate information
    # - Server banner grabbing
    
    # Simulated response
    server_types = ["nginx", "Apache", "Cloudflare", "Microsoft-IIS", "LiteSpeed"]
    technologies = ["PHP", "Node.js", "Python", "Java", "Ruby", "Go"]
    
    return {
        "server": random.choice(server_types),
        "technology": random.choice(technologies),
        "ssl_enabled": random.choice([True, False]),
        "cloud_provider": random.choice(["AWS", "Google Cloud", "Azure", "Cloudflare", None])
    }

@app.route("/check", methods=["POST"])
def check_host():
    data = request.json
    host = data.get("host")
    test_type = data.get("testType", "full")
    
    if not host:
        return jsonify({"error": "No host provided"}), 400
    
    result = {
        "host": host,
        "timestamp": datetime.now().isoformat(),
        "test_type": test_type,
        "reachable": False
    }
    
    try:
        # Always perform DNS lookup first
        dns_result = perform_dns_lookup(host)
        
        if not dns_result["success"]:
            result["error"] = f"DNS lookup failed: {dns_result.get('error', 'Unknown error')}"
            return jsonify(result)
        
        result["ip"] = dns_result["ip"]
        result["dns_time_ms"] = dns_result["time_ms"]
        
        # Perform tests based on type
        if test_type in ["full", "ping"]:
            ping_result = perform_ping_test(host)
            if ping_result["success"]:
                result["ping"] = ping_result
                result["latency_ms"] = ping_result["avg_latency_ms"]
                result["packet_loss"] = ping_result["packet_loss"]
                result["reachable"] = True
            else:
                result["reachable"] = False
                result["error"] = ping_result.get("error", "Ping test failed")
        
        if test_type in ["full", "port"] and result.get("reachable", False):
            port_results = check_common_ports(host)
            result["ports"] = port_results
        
        if test_type == "full" and result.get("reachable", False):
            server_info = get_server_info(host)
            result["server_info"] = server_info
        
        # If just DNS test
        if test_type == "dns":
            result["reachable"] = True
            result["latency_ms"] = dns_result["time_ms"]
        
        # Add to history
        history_entry = {
            "host": host,
            "ip": result.get("ip"),
            "timestamp": result["timestamp"],
            "test_type": test_type,
            "reachable": result["reachable"],
            "latency_ms": result.get("latency_ms")
        }
        history.append(history_entry)
        
        # Keep only last 100 entries
        if len(history) > 100:
            history.pop(0)
        
    except Exception as e:
        result["error"] = str(e)
    
    return jsonify(result)

@app.route("/history", methods=["GET"])
def get_history():
    """Get test history"""
    return jsonify(history[-50:])  # Return last 50 entries

@app.route("/batch-check", methods=["POST"])
def batch_check():
    """Check multiple hosts at once"""
    data = request.json
    hosts = data.get("hosts", [])
    
    if not hosts:
        return jsonify({"error": "No hosts provided"}), 400
    
    results = []
    
    for host in hosts[:10]:  # Limit to 10 hosts
        try:
            # Simulate checking (in real implementation, run actual checks)
            time.sleep(0.1)  # Small delay to prevent overwhelming
            result = perform_dns_lookup(host)
            results.append({
                "host": host,
                "reachable": result["success"],
                "ip": result.get("ip"),
                "latency_ms": result.get("time_ms", 0)
            })
        except Exception as e:
            results.append({
                "host": host,
                "reachable": False,
                "error": str(e)
            })
    
    return jsonify({"results": results})

@app.route("/stats", methods=["GET"])
def get_stats():
    """Get statistics about tests performed"""
    total_tests = len(history)
    successful_tests = sum(1 for h in history if h.get("reachable"))
    
    latencies = [h.get("latency_ms", 0) for h in history if h.get("reachable")]
    avg_latency = sum(latencies) / len(latencies) if latencies else 0
    
    return jsonify({
        "total_tests": total_tests,
        "successful_tests": successful_tests,
        "success_rate": round((successful_tests / total_tests * 100), 2) if total_tests > 0 else 0,
        "average_latency_ms": round(avg_latency, 2),
        "most_tested_host": max(set([h["host"] for h in history]), key=[h["host"] for h in history].count) if history else None
    })

@app.route("/")
def index():
    """Serve the main page"""
    return send_from_directory('.', 'index.html')

if __name__ == "__main__":
    print("NetPulse Server Starting...")
    print("Access the dashboard at: http://localhost:5000")
    print("API Endpoints:")
    print("  POST /check - Check a single host")
    print("  POST /batch-check - Check multiple hosts")
    print("  GET /history - Get test history")
    print("  GET /stats - Get server statistics")
    app.run(debug=True, port=5000)