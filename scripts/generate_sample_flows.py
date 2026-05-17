#!/usr/bin/env python3
"""生成合成流量数据，包含正常和异常模式"""
import json
import random

def generate_flows():
    flows = []
    base_time = 1715942400.0

    # Normal devices (5 devices)
    normal_macs = [f"AA:BB:CC:DD:EE:{i:02X}" for i in range(1, 6)]
    for mac in normal_macs:
        for j in range(50):
            flows.append({
                "src_mac": mac,
                "dst_mac": "FF:FF:FF:FF:FF:FF",
                "src_ip": f"192.168.1.{100 + normal_macs.index(mac)}",
                "dst_ip": f"192.168.1.{random.randint(1, 20)}",
                "port": random.choice([80, 443, 8080]),
                "bytes": random.randint(256, 4096),
                "packets": random.randint(5, 40),
                "duration": random.uniform(0.5, 3.0),
                "timestamp": base_time + j * 10,
                "protocol": random.choice(["TCP", "UDP"]),
                "flags": random.choice(["ACK", "SYN,ACK", None])
            })

    # Suspicious device - port scanning behavior
    suspicious_mac = "AA:BB:CC:DD:EE:10"
    for j in range(80):
        flows.append({
            "src_mac": suspicious_mac,
            "dst_mac": "FF:FF:FF:FF:FF:FF",
            "src_ip": "192.168.1.110",
            "dst_ip": f"192.168.1.{random.randint(1, 254)}",
            "port": random.randint(1, 65535),
            "bytes": random.randint(64, 256),
            "packets": random.randint(1, 3),
            "duration": 0.01,
            "timestamp": base_time + j * 5,
            "protocol": "TCP",
            "flags": "SYN"
        })

    # Bot-like device - DNS tunneling suspicion
    bot_mac = "AA:BB:CC:DD:EE:11"
    for j in range(60):
        flows.append({
            "src_mac": bot_mac,
            "dst_mac": "FF:FF:FF:FF:FF:FF",
            "src_ip": "192.168.1.111",
            "dst_ip": f"192.168.1.{10 + j % 5}",
            "port": 53,
            "bytes": random.randint(100, 200) if j % 3 == 0 else random.randint(30, 60),
            "packets": 1,
            "duration": 0.02,
            "timestamp": base_time + j * 8,
            "protocol": "UDP",
            "flags": None
        })

    # Data exfiltration pattern
    exfil_mac = "AA:BB:CC:DD:EE:12"
    for j in range(40):
        flows.append({
            "src_mac": exfil_mac,
            "dst_mac": "FF:FF:FF:FF:FF:FF",
            "src_ip": "192.168.1.112",
            "dst_ip": "8.8.8.8",
            "port": 443,
            "bytes": 4096 + random.randint(0, 1024),
            "packets": 20 + random.randint(0, 10),
            "duration": random.uniform(0.5, 1.0),
            "timestamp": base_time + j * 15,
            "protocol": "TCP",
            "flags": "ACK"
        })

    return flows

if __name__ == "__main__":
    flows = generate_flows()
    with open("data/sample_flows.json", "w") as f:
        json.dump(flows, f, indent=2)
    print(f"Generated {len(flows)} flow records to data/sample_flows.json")