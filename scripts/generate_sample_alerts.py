#!/usr/bin/env python3
"""生成示例告警记录"""
import json
import random
from datetime import datetime

SEVERITIES = ["low", "medium", "high", "critical"]
ALERT_TYPES = ["port_scan", "dns_tunneling", "data_exfiltration", "brute_force", "anomaly_traffic"]
DEVICES = [f"AA:BB:CC:DD:EE:{i:02X}" for i in range(0x10, 0x14)]

def generate_alerts(count=30):
    alerts = []
    base_time = 1715942400
    for i in range(count):
        device = random.choice(DEVICES)
        severity = random.choice(SEVERITIES)
        alert_type = random.choice(ALERT_TYPES)
        score = random.uniform(0.6, 0.95)

        recommendations = {
            "port_scan": "建议检查设备是否被入侵，隔离网络并更新防火墙规则",
            "dns_tunneling": "建议检查DNS服务器配置，启用DNS日志监控",
            "data_exfiltration": "建议立即断开外部连接，检查数据外流日志",
            "brute_force": "建议检查SSH/RDP登录尝试，禁用弱密码",
            "anomaly_traffic": "建议增加流量监控，分析异常通信模式"
        }

        alerts.append({
            "id": f"ALT-{i+1:04d}",
            "device_mac": device,
            "device_ip": f"192.168.1.{100 + DEVICES.index(device)}",
            "alert_type": alert_type,
            "severity": severity,
            "score": round(score, 3),
            "description": f"检测到{alert_type}行为，风险评分 {score:.2f}",
            "recommendation": recommendations[alert_type],
            "timestamp": base_time + i * 3600,
            "status": random.choice(["pending", "acknowledged", "resolved"])
        })
    return alerts

if __name__ == "__main__":
    alerts = generate_alerts(30)
    with open("data/sample_alerts.json", "w", encoding="utf-8") as f:
        json.dump(alerts, f, indent=2, ensure_ascii=False)
    print(f"Generated {len(alerts)} alerts to data/sample_alerts.json")